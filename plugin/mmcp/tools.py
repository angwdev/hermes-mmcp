"""Agent-facing tools: mmcp_status and mmcp_reconnect (toolset ``mmcp_kit``)."""

from __future__ import annotations

import json
from typing import Any, Callable, Optional

from . import bridge, settings as _settings

TOOLSET = "mmcp_kit"

STATUS_SCHEMA = {
    "name": "mmcp_status",
    "description": (
        "Check the link to the Minecraft server (MMCP): whether Hermes is connected, how many MMCP "
        "tools are loaded, and the reconnect watchdog's state. Use it when MMCP tools are missing or "
        "failing before telling the player the server is unreachable."
    ),
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
}

RECONNECT_SCHEMA = {
    "name": "mmcp_reconnect",
    "description": (
        "Reconnect Hermes to the Minecraft server's MCP endpoint (MMCP) now, then report the new "
        "status. Use it once when mmcp_status shows the link is down or the tool list is short, "
        "for example right after the Minecraft server restarted."
    ),
    "parameters": {
        "type": "object",
        "properties": {"reason": {"type": "string", "description": "Short reason, for the log."}},
        "additionalProperties": False,
    },
}


def _status_payload(s, watchdog=None) -> dict:
    entry = _settings.server_entry(s.server)
    url = str(entry.get("url") or "")
    info = bridge.server_status(s.server)
    out = {
        "server": s.server,
        "configured": bool(entry),
        "url": url,
        "hermes_status": info.get("status"),
        "tools": info.get("tools", 0),
    }
    if info.get("error"):
        out["error"] = str(info["error"])[:300]
    if info.get("needs_auth"):
        out["needs_auth"] = True
    if watchdog is not None:
        st = watchdog.state
        out["watchdog"] = {
            "enabled": True, "port_up": st.port_up, "max_tools_seen": st.max_tools,
            "reconnects_ok": st.reconnects_ok, "last_reason": st.last_reason, "last_result": st.last_result,
            "blocked": st.blocked or None,
        }
    else:
        out["watchdog"] = {"enabled": False}
    if not entry:
        out["hint"] = (f"mcp_servers.{s.server} is not configured. Set MMCP_URL and MMCP_TOKEN on the "
                       f"container, or run `hermes mmcp connect`.")
    return out


def make_handlers(s, get_watchdog: Callable[[], Optional[object]]):
    def status_handler(args: dict, **_: Any) -> str:
        return json.dumps(_status_payload(s, get_watchdog()))

    def reconnect_handler(args: dict, **_: Any) -> str:
        reason = str((args or {}).get("reason") or "agent request")[:120]
        info = bridge.server_status(s.server)
        err = str(info.get("error") or "").lower()
        if info.get("needs_auth") or any(m in err for m in ("401", "403", "unauthorized", "locked out")):
            return json.dumps({"ok": False, "error": "MMCP rejected Hermes's token; an operator must run "
                                                      "`hermes mmcp connect` with a valid token.",
                               "status": _status_payload(s, get_watchdog())})
        ok, how = bridge.reconnect(s.server, reason)
        return json.dumps({"ok": ok, "how": how, "status": _status_payload(s, get_watchdog())})

    return status_handler, reconnect_handler
