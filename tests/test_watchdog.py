"""Watchdog decision logic, with a fake clock, fake probe and fake Hermes status."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin"))

from mmcp.settings import Settings  # noqa: E402
from mmcp.watchdog import Watchdog  # noqa: E402


class World:
    def __init__(self):
        self.t = 1000.0
        self.up = True
        self.status = {"status": "connected", "tools": 120}
        self.calls = []
        self.result = (True, "signalled")
        self.tools_after = None   # tool count a successful reconnect yields (None = keep current, min 120)

    def clock(self):
        return self.t

    def reconnect(self, server, reason):
        self.calls.append(reason)
        if self.result[0]:
            n = self.tools_after if self.tools_after is not None else (self.status.get("tools") or 120)
            self.status = {"status": "connected", "tools": n}
        return self.result


def make(w, tmp_path=None, **kw):
    s = Settings(server="mmcp", watchdog=True, interval=10, grace=20, max_attempts=kw.get("max_attempts", 6))
    return Watchdog(s, url_fn=lambda: "http://mmcp:8765/mcp", probe=lambda url: w.up,
                    status=lambda name: dict(w.status), reconnect=w.reconnect,
                    state_path=(tmp_path / "watchdog.json") if tmp_path else None, clock=w.clock)


def run(wd, w, seconds, step=10):
    for _ in range(int(seconds / step)):
        w.t += step
        wd.tick()


def test_healthy_link_does_nothing():
    w = World()
    wd = make(w)
    run(wd, w, 300)
    assert w.calls == []
    assert wd.state.max_tools == 120


def test_outage_then_recovery_forces_one_reconnect_after_grace():
    w = World()
    wd = make(w)
    run(wd, w, 30)
    w.up = False
    w.status = {"status": "failed", "tools": 0}
    run(wd, w, 120)
    assert w.calls == []                       # nothing while the port is down
    w.up = True
    w.t += 10; wd.tick()                       # port back, grace not over yet
    assert w.calls == []
    run(wd, w, 20)                             # grace (20 s) passed
    assert w.calls == ["MMCP came back after an outage"]
    run(wd, w, 200)
    assert len(w.calls) == 1                   # no repeat once connected
    assert wd.state.down_since is None


def test_stale_connected_session_is_reconnected_after_restart():
    w = World()
    wd = make(w)
    run(wd, w, 20)
    w.up = False                               # Hermes still says "connected" (stale session)
    run(wd, w, 20)
    w.up = True
    run(wd, w, 30)
    assert w.calls == ["MMCP came back after an outage"]


def test_short_tool_list_is_retried_at_most_twice():
    w = World()
    wd = make(w)
    run(wd, w, 20)                             # max_tools = 120
    w.up = False
    run(wd, w, 20)
    w.up = True
    w.status = {"status": "connected", "tools": 80}   # modules not registered yet
    run(wd, w, 30)
    assert w.calls == ["MMCP came back after an outage"]
    run(wd, w, 200)
    reasons = [c for c in w.calls if c.startswith("tool list incomplete")]
    assert len(reasons) == 2
    assert wd.state.max_tools == 80            # accepted after two tries
    n = len(w.calls)
    run(wd, w, 300)
    assert len(w.calls) == n


def test_short_tool_list_fixed_by_reconnect():
    w = World()
    wd = make(w)
    run(wd, w, 20)
    w.up = False
    run(wd, w, 20)
    w.up = True
    w.status = {"status": "connected", "tools": 80}
    run(wd, w, 30)
    w.status = {"status": "connected", "tools": 120}  # the recheck reconnect gets everything
    run(wd, w, 100)
    assert not any(c.startswith("tool list incomplete") for c in w.calls)


def test_failed_status_retries_with_backoff_and_cap():
    w = World()
    w.status = {"status": "failed", "tools": 0, "error": "connection refused"}
    w.result = (False, "signalled")
    wd = make(w, max_attempts=3)
    run(wd, w, 2000)
    assert len(w.calls) == 3                   # capped
    assert all(c.startswith("Hermes status") for c in w.calls)


def test_auth_failures_are_never_retried():
    w = World()
    w.status = {"status": "failed", "tools": 0, "error": "HTTP 401 Unauthorized"}
    wd = make(w)
    run(wd, w, 600)
    assert w.calls == []
    assert wd.state.blocked == "auth_error"
    w.status = {"status": "failed", "tools": 0, "needs_auth": True}
    run(wd, w, 600)
    assert w.calls == []


def test_operator_request_file(tmp_path):
    w = World()
    wd = make(w, tmp_path)
    run(wd, w, 20)
    (tmp_path / "reconnect.request").write_text("x")
    w.t += 10; wd.tick()
    assert w.calls == ["operator request"]
    assert not (tmp_path / "reconnect.request").exists()
    wd.save()
    assert (tmp_path / "watchdog.json").exists()


def test_operator_request_while_port_down_is_held():
    w = World()
    wd = make(w)
    w.up = False
    run(wd, w, 30)
    assert w.calls == []


def test_config_errors_are_not_retried():
    w = World()
    w.status = {"status": "failed", "tools": 0,
                "error": "MCP server 'mmcp': ${MMCP_TOKEN} in url/headers is not set in this profile's .env"}
    wd = make(w)
    run(wd, w, 300)
    assert w.calls == [] and wd.state.blocked == "config_error"
