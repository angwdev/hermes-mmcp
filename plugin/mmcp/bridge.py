"""The few places the plugin reaches into Hermes's MCP client.

Hermes has no plugin API to revive a parked MCP server, so this module uses the same internal
calls Hermes's own reload path uses. Everything is guarded: on a Hermes version where a name
moved, the functions report "unsupported" instead of raising, and the image pins the Hermes
version these were tested against (see Dockerfile HERMES_IMAGE).
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger("hermes.plugins.mmcp")


def server_status(name: str) -> dict:
    """Hermes's view of MCP server ``name``: status (connected / failed / connecting / lazy /
    configured / disabled / missing / unsupported), tools, error, needs_auth."""
    try:
        from tools.mcp.discovery import get_mcp_status
    except Exception as exc:  # pragma: no cover - depends on the Hermes build
        return {"name": name, "status": "unsupported", "error": f"{type(exc).__name__}: {exc}"}
    try:
        for entry in get_mcp_status() or []:
            if entry.get("name") == name:
                return dict(entry)
    except Exception as exc:
        return {"name": name, "status": "unsupported", "error": f"{type(exc).__name__}: {exc}"}
    return {"name": name, "status": "missing", "tools": 0}


def _live_server(name: str):
    from tools.mcp.common import _core
    from tools.mcp import discovery
    resolve = getattr(discovery, "_resolve_server_key", None)
    with _core._lock:
        if resolve is not None:
            return _core._servers.get(resolve(name))
        for key, srv in _core._servers.items():
            if (key if isinstance(key, str) else key[-1]) == name:
                return srv
    return None


def reconnect(name: str, reason: str, timeout: float = 20.0) -> tuple[bool, str]:
    """Ask Hermes to rebuild the connection to ``name`` now. Returns (ok, how)."""
    try:
        from tools.mcp import discovery
        from tools.mcp import loop as mcp_loop
    except Exception as exc:  # pragma: no cover
        return False, f"unsupported: {type(exc).__name__}: {exc}"
    try:
        srv = _live_server(name)
    except Exception as exc:
        srv = None
        logger.debug("mmcp: server lookup failed: %s", exc)
    task = getattr(srv, "_task", None) if srv is not None else None
    if srv is not None and task is not None and not task.done():
        signal = getattr(mcp_loop, "_signal_reconnect_and_wait", None)
        if signal is None:
            return False, "unsupported: no reconnect signal in this Hermes build"
        ok = bool(signal(name, srv, op_description=f"mmcp watchdog ({reason})", timeout=timeout))
        return ok, "signalled"
    # No running task (first connect failed, or it was torn down): clear the connect cooldown and
    # let discovery connect it again, the same thing an explicit reload does.
    try:
        discovery.retry_mcp_connections_now()
        discovery.reconcile_mcp_servers_with_config()
    except Exception as exc:
        return False, f"rediscovery failed: {type(exc).__name__}: {exc}"
    try:
        return name in (discovery.mcp_servers_ready() or []), "rediscovered"
    except Exception:
        return False, "rediscovered (state unknown)"


def mcp_loop_running() -> Optional[bool]:
    try:
        from tools.mcp.common import _core
        loop = getattr(_core, "_mcp_loop", None)
        return bool(loop is not None and loop.is_running())
    except Exception:
        return None


def apply_config(name: str) -> str:
    """Pick up a changed ``mcp_servers.<name>`` entry (new URL, new token) without a restart:
    restart the live connection when its inputs changed, then connect it if it is not live."""
    notes = []
    try:
        from tools.mcp import discovery
    except Exception as exc:  # pragma: no cover
        return f"unsupported: {exc}"
    restart = getattr(discovery, "restart_mcp_servers_with_new_inputs", None)
    if restart is not None:
        try:
            if restart({name}):
                notes.append("restarted with new inputs")
        except Exception as exc:
            notes.append(f"restart failed: {type(exc).__name__}")
    try:
        discovery.retry_mcp_connections_now()
        changes = discovery.reconcile_mcp_servers_with_config() or {}
        if changes.get("added"):
            notes.append("connected " + ", ".join(changes["added"]))
    except Exception as exc:
        notes.append(f"reconcile failed: {type(exc).__name__}")
    return "; ".join(notes) or "no config change"
