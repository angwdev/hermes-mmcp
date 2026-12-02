"""hermes-mmcp: MMCP (Minecraft MCP server) integration for Hermes Agent.

register(ctx) wires:
  * tools ``mmcp_status`` / ``mmcp_reconnect`` (toolset ``mmcp_kit``)
  * skills ``mmcp:mmcp-operator`` and ``mmcp:mmcp-builder``
  * CLI ``hermes mmcp status|test|connect|reconnect``
  * the reconnect watchdog (gateway process only; see watchdog.py)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

from . import bridge, cli, probe, settings as _settings, tools
from .watchdog import Watchdog

__version__ = "0.1.0"
logger = logging.getLogger("hermes.plugins.mmcp")
_HERE = Path(__file__).resolve().parent
_watchdog: Optional[Watchdog] = None


def _is_gateway_process() -> bool:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    return len(args) >= 2 and args[0] == "gateway" and args[1] in ("run", "start")


def _url_for(server: str) -> str:
    return str(_settings.server_entry(server).get("url") or "")


def _probe(url: str) -> Optional[bool]:
    ep = _settings.endpoint(url)
    return probe.tcp_up(*ep) if ep else None


def _reconnect(server: str, reason: str) -> tuple:
    if reason == "operator request":
        note = bridge.apply_config(server)
        ok, how = bridge.reconnect(server, reason)
        return ok, f"{how}; {note}"
    return bridge.reconnect(server, reason)


def register(ctx) -> None:
    # plugins.entries.mmcp.settings.<key> in config.yaml; environment variables win (settings.py).
    plugin_cfg = {}
    for key in ("server", "watchdog", "interval", "grace", "max_attempts"):
        try:
            value = ctx.get_config(key)
        except Exception:
            value = None
        if value is not None:
            plugin_cfg[key] = value
    s = _settings.Settings.load(plugin_cfg)

    status_handler, reconnect_handler = tools.make_handlers(s, lambda: _watchdog)
    ctx.register_tool(name="mmcp_status", toolset=tools.TOOLSET, schema=tools.STATUS_SCHEMA,
                      handler=status_handler, description=tools.STATUS_SCHEMA["description"], emoji="⛏")
    ctx.register_tool(name="mmcp_reconnect", toolset=tools.TOOLSET, schema=tools.RECONNECT_SCHEMA,
                      handler=reconnect_handler, description=tools.RECONNECT_SCHEMA["description"], emoji="🔌")

    for skill in ("mmcp-operator", "mmcp-builder"):
        path = _HERE / "skills" / skill / "SKILL.md"
        try:
            ctx.register_skill(skill, path)
        except Exception as exc:
            logger.warning("mmcp: could not register skill %s: %s", skill, exc)

    try:
        ctx.register_cli_command("mmcp", "MMCP (Minecraft MCP server) link: status, test, connect, reconnect",
                                 cli.setup, lambda args: sys.exit(cli.handle(args)),
                                 description=cli.__doc__ or "")
    except Exception as exc:
        logger.debug("mmcp: CLI command not registered: %s", exc)

    if s.watchdog and _is_gateway_process():
        _start_watchdog(ctx, s)


def _start_watchdog(ctx, s) -> None:
    global _watchdog
    if _watchdog is not None:
        return
    try:
        state = _settings.state_dir() / "watchdog.json"
    except OSError:
        state = None
    _watchdog = Watchdog(s, url_fn=lambda: _url_for(s.server), probe=_probe, status=bridge.server_status,
                         reconnect=_reconnect, state_path=state)
    _watchdog.start()
    try:
        ctx.on_unload(_stop_watchdog)
    except Exception:
        pass


def _stop_watchdog() -> None:
    global _watchdog
    if _watchdog is not None:
        _watchdog.stop()
        _watchdog = None
