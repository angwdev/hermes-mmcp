"""Network probes for MMCP: a bare TCP check (no credentials, so it can never trip MMCP's
bad-token lockout) and a small streamable-HTTP MCP client for `hermes mmcp test/connect`."""

from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request
from typing import Any, Optional

PROTOCOL = "2025-06-18"
CLIENT = {"name": "hermes-mmcp", "version": "0.1.0"}


def tcp_up(host: str, port: int, timeout: float = 2.0, hold: float = 0.6) -> bool:
    """True when something is really serving host:port.

    Connects and sends NOTHING (so MMCP never sees a request without a token, which would count
    toward its lockout), then waits ``hold`` seconds: a live HTTP server keeps the idle connection
    open, while Docker's userland proxy for a published port accepts the connect and closes it at
    once when the container behind it is down."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(hold)
            try:
                return sock.recv(1) != b""
            except socket.timeout:
                return True
            except OSError:
                return False
    except OSError:
        return False


class McpHttpError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


def _parse_body(raw: bytes, content_type: str) -> Any:
    text = raw.decode("utf-8", "replace")
    if "text/event-stream" in content_type:
        # Take the last JSON-RPC message from the SSE stream.
        last = None
        for line in text.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload:
                    try:
                        last = json.loads(payload)
                    except ValueError:
                        continue
        return last
    return json.loads(text) if text.strip() else None


class McpSession:
    """One short MCP session over streamable HTTP. Always use as a context manager so the session
    is deleted again (MMCP caps concurrent sessions)."""

    def __init__(self, url: str, headers: dict, timeout: float = 15.0):
        self.url, self.headers, self.timeout = url, dict(headers), timeout
        self.session_id: Optional[str] = None
        self.server_info: dict = {}
        self._id = 0

    def _request(self, method: str, body: Optional[dict]) -> tuple[int, dict, Any]:
        headers = {"Accept": "application/json, text/event-stream", **self.headers}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
            headers["MCP-Protocol-Version"] = PROTOCOL
        req = urllib.request.Request(self.url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                return resp.status, dict(resp.headers), _parse_body(raw, resp.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:300] if e.fp else e.reason
            raise McpHttpError(e.code, str(msg).strip() or str(e.reason)) from None

    def rpc(self, method: str, params: Optional[dict] = None) -> Any:
        self._id += 1
        _, _, body = self._request("POST", {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}})
        if isinstance(body, dict) and "error" in body:
            raise McpHttpError(200, json.dumps(body["error"])[:300])
        return (body or {}).get("result") if isinstance(body, dict) else None

    def __enter__(self) -> "McpSession":
        self._id += 1
        status, headers, body = self._request("POST", {
            "jsonrpc": "2.0", "id": self._id, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT}})
        lower = {k.lower(): v for k, v in headers.items()}
        self.session_id = lower.get("mcp-session-id")
        result = (body or {}).get("result") if isinstance(body, dict) else None
        self.server_info = (result or {}).get("serverInfo") or {}
        try:
            self._request("POST", {"jsonrpc": "2.0", "method": "notifications/initialized"})
        except McpHttpError:
            pass
        return self

    def __exit__(self, *exc) -> None:
        if self.session_id:
            try:
                self._request("DELETE", None)
            except Exception:
                pass

    def list_tools(self) -> list[dict]:
        tools, cursor = [], None
        for _ in range(50):
            result = self.rpc("tools/list", {"cursor": cursor} if cursor else {}) or {}
            tools.extend(result.get("tools") or [])
            cursor = result.get("nextCursor")
            if not cursor:
                break
        return tools


def check(url: str, headers: dict, timeout: float = 15.0) -> dict:
    """Authenticated round trip: initialize + tools/list. Returns a summary dict; raises McpHttpError."""
    t0 = time.monotonic()
    with McpSession(url, headers, timeout) as s:
        tools = s.list_tools()
        return {"server": s.server_info, "tools": len(tools),
                "tool_names": sorted(t.get("name", "") for t in tools),
                "ms": int((time.monotonic() - t0) * 1000)}
