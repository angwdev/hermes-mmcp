"""Reconnect watchdog.

Problem it solves: when the Minecraft server restarts, Hermes's MCP client burns its reconnect
retries while MMCP is down and then parks the server, re-probing only every 5 minutes and
backing off to an hour. MMCP also opens its HTTP port before every tool is registered, so a
connect that lands too early can miss module tools.

What it does, every ``interval`` seconds, in the gateway process only:
  1. TCP-probe MMCP's host:port (no credentials, so it can never trip MMCP's bad-token lockout).
  2. If the port was seen down and has now been up for ``grace`` seconds: force a reconnect,
     even when Hermes still thinks it is connected (its session died with the old server).
  3. If the port is up but Hermes's status is failed/parked: reconnect, with backoff.
  4. After a reconnect, if fewer tools came back than the most seen before, retry once the grace
     period has passed again (MMCP was still registering module tools).
  5. Never retries a server parked on rejected credentials (``needs_auth``) or with an HTTP
     401/403 error: a bad token must be fixed by the operator, and retries would lock the address out.

State is written to ``$HERMES_HOME/mmcp/watchdog.json`` so `hermes mmcp status` (another process)
can show it; `hermes mmcp reconnect` drops ``reconnect.request`` there to ask for a reconnect.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger("hermes.plugins.mmcp")

AUTH_MARKERS = ("401", "403", "unauthorized", "forbidden", "locked out", "429")
# Configuration errors a reconnect cannot fix (a ${VAR} with no value, a URL that is not MCP).
CONFIG_MARKERS = ("is not set", "not an mcp endpoint", "invalid", "non-mcp")


@dataclass
class WatchState:
    server: str = "mmcp"
    url: str = ""
    port_up: Optional[bool] = None
    down_since: Optional[float] = None
    up_since: Optional[float] = None
    hermes_status: str = "unknown"
    tools: int = 0
    max_tools: int = 0
    last_attempt: Optional[float] = None
    last_reason: str = ""
    last_result: str = ""
    attempts: int = 0
    reconnects_ok: int = 0
    rechecks: int = 0
    recheck_at: Optional[float] = None
    blocked: str = ""
    updated: float = field(default_factory=time.time)


class Watchdog:
    """Pure decision logic plus a thread driver. ``probe``, ``status`` and ``reconnect`` are
    injected so the logic is unit-testable without Hermes."""

    def __init__(self, settings, *, url_fn: Callable[[], str], probe: Callable[[str], Optional[bool]],
                 status: Callable[[str], dict], reconnect: Callable[[str, str], tuple],
                 state_path: Optional[Path] = None, clock: Callable[[], float] = time.monotonic):
        self.s = settings
        self.url_fn, self.probe, self.status, self.do_reconnect = url_fn, probe, status, reconnect
        self.state_path = state_path
        self.clock = clock
        self.state = WatchState(server=settings.server)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._wall_offset = time.time() - clock()

    # ---- decision logic -------------------------------------------------------------------
    def _backoff(self) -> float:
        # interval, 2x, 4x ... capped at 5 minutes; resets after a success.
        return min(self.s.interval * (2 ** max(0, self.state.attempts - 1)), 300.0)

    def tick(self) -> Optional[str]:
        """One pass. Returns the reconnect reason when a reconnect was attempted."""
        st, now = self.state, self.clock()
        st.url = self.url_fn() or ""
        up = self.probe(st.url) if st.url else None
        info = self.status(st.server) or {}
        st.hermes_status = str(info.get("status", "unknown"))
        st.tools = int(info.get("tools") or 0)
        if st.hermes_status == "connected":
            st.max_tools = max(st.max_tools, st.tools)
        err = str(info.get("error") or "").lower()
        st.blocked = ("needs_auth" if info.get("needs_auth")
                      else "auth_error" if err and any(m in err for m in AUTH_MARKERS)
                      else "config_error" if err and any(m in err for m in CONFIG_MARKERS) else "")

        requested = self._take_request()
        if up is None:
            st.port_up = None
            return self._maybe("operator request", now) if requested else None
        if not up:
            if st.port_up is not False:
                logger.info("mmcp watchdog: %s is unreachable; waiting for it to come back", st.url)
            st.port_up, st.up_since = False, None
            st.down_since = st.down_since or now
            return None
        if st.port_up is False or st.up_since is None:
            st.up_since = now
        st.port_up = True

        if requested:
            return self._maybe("operator request", now, force=True)
        if st.blocked:
            return None
        settled = now - st.up_since >= self.s.grace
        if st.down_since is not None:
            if settled:
                return self._maybe("MMCP came back after an outage", now, force=True, after_outage=True)
            return None
        if st.recheck_at is not None and now >= st.recheck_at:
            st.recheck_at = None
            if st.hermes_status == "connected" and st.tools < st.max_tools:
                if st.rechecks >= 2:
                    # Two tries already: the server really has fewer tools now (a module was removed).
                    st.max_tools, st.rechecks = st.tools, 0
                    return None
                st.rechecks += 1
                return self._maybe(f"tool list incomplete ({st.tools} < {st.max_tools})", now, force=True)
            st.rechecks = 0
        if st.hermes_status in ("failed", "missing") and settled:
            return self._maybe(f"Hermes status '{st.hermes_status}'", now)
        return None

    def _maybe(self, reason: str, now: float, force: bool = False, after_outage: bool = False) -> Optional[str]:
        st = self.state
        if not force and st.last_attempt is not None and now - st.last_attempt < self._backoff():
            return None
        if not force and st.attempts >= self.s.max_attempts:
            return None
        st.last_attempt, st.last_reason = now, reason
        st.attempts += 1
        try:
            ok, how = self.do_reconnect(st.server, reason)
        except Exception as exc:  # never let the watchdog die
            ok, how = False, f"{type(exc).__name__}: {exc}"
        st.last_result = f"{'ok' if ok else 'failed'} ({how})"
        log = logger.info if ok else logger.warning
        log("mmcp watchdog: reconnect '%s' because %s: %s", st.server, reason, st.last_result)
        if ok:
            st.attempts, st.reconnects_ok = 0, st.reconnects_ok + 1
            if after_outage:
                st.down_since = None
            # Look again once MMCP has had time to register module tools.
            st.recheck_at = now + max(self.s.grace, 15.0)
        elif after_outage:
            # Keep the outage flag so the next settled tick tries again (with backoff via attempts).
            st.up_since = now
        return reason

    # ---- operator request file / state file ----------------------------------------------
    def _request_path(self) -> Optional[Path]:
        return self.state_path.with_name("reconnect.request") if self.state_path else None

    def _take_request(self) -> bool:
        p = self._request_path()
        if p is None or not p.exists():
            return False
        try:
            p.unlink()
        except OSError:
            pass
        return True

    def save(self) -> None:
        if not self.state_path:
            return
        st = asdict(self.state)
        for k in ("down_since", "up_since", "last_attempt", "recheck_at"):
            if st[k] is not None:
                st[k] = round(st[k] + self._wall_offset, 1)
        st["updated"] = round(time.time(), 1)
        st["pid"] = os.getpid()
        tmp = self.state_path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(st, indent=1))
            os.replace(tmp, self.state_path)
        except OSError as exc:
            logger.debug("mmcp watchdog: cannot write state: %s", exc)

    # ---- thread driver ----------------------------------------------------------------------
    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="mmcp-watchdog", daemon=True)
        self._thread.start()
        logger.info("mmcp watchdog started for MCP server '%s' (every %.0fs, grace %.0fs)",
                    self.s.server, self.s.interval, self.s.grace)

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        # Let the gateway finish its own MCP discovery first.
        if self._stop.wait(min(30.0, self.s.interval * 3)):
            return
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as exc:
                logger.debug("mmcp watchdog tick failed: %s", exc)
            self.save()
            self._stop.wait(self.s.interval)
