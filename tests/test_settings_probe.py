"""Settings parsing, header resolution and the MCP HTTP client against a local fake server."""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin"))

from mmcp import probe, settings  # noqa: E402


def test_settings_env_beats_config_and_clamps():
    s = settings.Settings.load({"interval": 30, "server": "x"}, env={"MMCP_WATCHDOG_INTERVAL": "0.5"})
    assert s.server == "x" and s.interval == 2.0
    assert settings.Settings.load({}, env={"MMCP_WATCHDOG": "off"}).watchdog is False


def test_endpoint():
    assert settings.endpoint("http://mmcp:8765/mcp") == ("mmcp", 8765)
    assert settings.endpoint("https://a.b/mcp") == ("a.b", 443)
    assert settings.endpoint("ftp://x") is None


def test_resolve_headers(monkeypatch):
    monkeypatch.setenv("T_OK", "abc")
    h, missing = settings.resolve_headers({"Authorization": "Bearer ${T_OK}", "X": "${env:T_NOPE}"})
    assert h["Authorization"] == "Bearer abc" and missing == ["T_NOPE"]


class FakeMcp(BaseHTTPRequestHandler):
    sessions = set()

    def log_message(self, *a):
        pass

    def _reply(self, code, body=None, headers=None, sse=False):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if body is None:
            self.end_headers()
            return
        data = json.dumps(body)
        if sse:
            data = f"event: message\ndata: {data}\n\n"
        raw = data.encode()
        self.send_header("Content-Type", "text/event-stream" if sse else "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer good":
            return self._reply(401, {"error": "bad token"})
        msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if msg["method"] == "initialize":
            FakeMcp.sessions.add("s1")
            return self._reply(200, {"jsonrpc": "2.0", "id": msg["id"], "result": {
                "protocolVersion": probe.PROTOCOL, "serverInfo": {"name": "MMCP", "version": "9"}}},
                {"Mcp-Session-Id": "s1"})
        if msg["method"] == "notifications/initialized":
            return self._reply(202)
        if msg["method"] == "tools/list":
            assert self.headers.get("Mcp-Session-Id") == "s1"
            cur = (msg.get("params") or {}).get("cursor")
            if not cur:
                return self._reply(200, {"jsonrpc": "2.0", "id": msg["id"], "result": {
                    "tools": [{"name": "server_status"}], "nextCursor": "p2"}}, sse=True)
            return self._reply(200, {"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": [{"name": "block_get"}]}})

    def do_DELETE(self):
        FakeMcp.sessions.discard(self.headers.get("Mcp-Session-Id"))
        self._reply(204)


def _serve():
    srv = HTTPServer(("127.0.0.1", 0), FakeMcp)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/mcp"


def test_check_ok_and_session_closed():
    srv, url = _serve()
    try:
        r = probe.check(url, {"Authorization": "Bearer good"})
        assert r["tools"] == 2 and r["tool_names"] == ["block_get", "server_status"]
        assert r["server"]["name"] == "MMCP"
        assert FakeMcp.sessions == set()
        assert probe.tcp_up("127.0.0.1", srv.server_port)
    finally:
        srv.shutdown()


def test_check_bad_token():
    srv, url = _serve()
    try:
        try:
            probe.check(url, {"Authorization": "Bearer bad"})
            raise AssertionError("expected McpHttpError")
        except probe.McpHttpError as e:
            assert e.status == 401
    finally:
        srv.shutdown()


def test_tcp_up_detects_accept_then_close():
    import socket as so
    srv = so.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)
    port = srv.getsockname()[1]

    def closer():
        while True:
            try:
                c, _ = srv.accept()
            except OSError:
                return
            c.close()                       # like docker-proxy with no backend
    threading.Thread(target=closer, daemon=True).start()
    try:
        assert probe.tcp_up("127.0.0.1", port) is False
    finally:
        srv.close()
    assert probe.tcp_up("127.0.0.1", port) is False   # nothing listening


def test_tcp_up_idle_server_is_up():
    import socket as so
    srv = so.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)
    port = srv.getsockname()[1]
    held = []
    threading.Thread(target=lambda: held.append(srv.accept()), daemon=True).start()
    try:
        assert probe.tcp_up("127.0.0.1", port, hold=0.3) is True
    finally:
        srv.close()
