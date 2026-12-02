"""`hermes mmcp ...`: operator commands.

  hermes mmcp status [--auth]      config, reachability, watchdog state (--auth: also log in and count tools)
  hermes mmcp test [--names]       authenticated MCP round trip: initialize + tools/list
  hermes mmcp connect [--url URL] [--token-stdin]
                                   check a token against MMCP, then save it (.env) and the mcp_servers entry
  hermes mmcp reconnect            ask the running gateway's watchdog to reconnect now

Tokens are read from a hidden prompt or stdin, never from the command line, and never printed.
"""

from __future__ import annotations

import getpass
import json
import sys
import time
from typing import Optional

from . import probe, settings as _settings

TOKEN_VAR = "MMCP_TOKEN"


def setup(parser) -> None:
    sub = parser.add_subparsers(dest="mmcp_command")
    p = sub.add_parser("status", help="Show the MMCP link: config, reachability, watchdog")
    p.add_argument("--auth", action="store_true", help="Also log in with the saved token and count tools")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p = sub.add_parser("test", help="Log in to MMCP and list its tools")
    p.add_argument("--names", action="store_true", help="Print every tool name")
    p = sub.add_parser("connect", help="Check a token against MMCP and save it")
    p.add_argument("--url", help="MMCP endpoint, e.g. http://minecraft:8765/mcp (default: current or MMCP_URL)")
    p.add_argument("--token-stdin", action="store_true", help="Read the token from stdin instead of a prompt")
    p.add_argument("--token-var", default=TOKEN_VAR, help="Env var that holds the token (default MMCP_TOKEN)")
    sub.add_parser("reconnect", help="Ask the running gateway to reconnect to MMCP now")


def handle(args) -> int:
    s = _settings.Settings.load()
    cmd = getattr(args, "mmcp_command", None) or "status"
    try:
        if cmd == "status":
            return _status(s, auth=getattr(args, "auth", False), as_json=getattr(args, "json", False))
        if cmd == "test":
            return _test(s, names=getattr(args, "names", False))
        if cmd == "connect":
            return _connect(s, args.url, args.token_stdin, args.token_var)
        if cmd == "reconnect":
            return _reconnect(s)
    except KeyboardInterrupt:
        return 130
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------------------------
def _auth_headers(entry: dict) -> tuple[dict, list[str]]:
    return _settings.resolve_headers(entry.get("headers") or {})


def _read_state() -> Optional[dict]:
    try:
        return json.loads((_settings.state_dir() / "watchdog.json").read_text())
    except (OSError, ValueError):
        return None


def _status(s, auth: bool, as_json: bool) -> int:
    cfg = _settings.load_raw_config()
    entry = _settings.server_entry(s.server, cfg)
    url = str(entry.get("url") or "")
    enabled = "mmcp" in ((cfg.get("plugins") or {}).get("enabled") or [])
    headers, missing = _auth_headers(entry)
    ep = _settings.endpoint(url) if url else None
    out = {
        "server": s.server, "configured": bool(entry), "url": url, "plugin_enabled": enabled,
        "auth_header": "set" if headers.get("Authorization") and not missing else
                       (f"missing variable(s): {', '.join(missing)}" if missing else "none"),
        "reachable": probe.tcp_up(*ep) if ep else None,
        "api_server_toolsets": (cfg.get("platform_toolsets") or {}).get("api_server"),
        "watchdog": _read_state(),
    }
    if auth and url:
        try:
            r = probe.check(url, headers)
            out["login"] = {"ok": True, "tools": r["tools"], "server": r["server"], "ms": r["ms"]}
        except probe.McpHttpError as e:
            out["login"] = {"ok": False, "error": str(e)}
        except OSError as e:
            out["login"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if as_json:
        print(json.dumps(out, indent=1))
        return 0
    print(f"MCP server name : {s.server}")
    print(f"configured      : {'yes' if entry else 'no (set MMCP_URL + MMCP_TOKEN, or run: hermes mmcp connect)'}")
    if url:
        print(f"url             : {url}")
        print(f"auth header     : {out['auth_header']}")
        print(f"reachable (tcp) : {out['reachable']}")
    print(f"plugin enabled  : {enabled}")
    print(f"api_server tools: {out['api_server_toolsets'] or 'Hermes default (all toolsets)'}")
    if "login" in out:
        lg = out["login"]
        print(f"login           : " + (f"ok, {lg['tools']} tools, {lg['server'].get('name', '?')} "
                                       f"{lg['server'].get('version', '')} ({lg['ms']} ms)" if lg["ok"] else lg["error"]))
    st = out["watchdog"]
    if st:
        age = time.time() - float(st.get("updated") or 0)
        print(f"watchdog        : pid {st.get('pid')}, updated {age:.0f}s ago; hermes status "
              f"'{st.get('hermes_status')}', {st.get('tools')} tools (max seen {st.get('max_tools')}), "
              f"port {'up' if st.get('port_up') else 'down' if st.get('port_up') is False else '?'}")
        if st.get("last_reason"):
            print(f"last reconnect  : {st.get('last_reason')} -> {st.get('last_result')}")
        if st.get("blocked"):
            print(f"blocked         : {st['blocked']} (fix the token or URL: hermes mmcp connect)")
    else:
        print("watchdog        : no state yet (gateway not running, or MMCP_WATCHDOG=false)")
    return 0


def _test(s, names: bool) -> int:
    entry = _settings.server_entry(s.server)
    url = str(entry.get("url") or "")
    if not url:
        print(f"mcp_servers.{s.server} is not configured", file=sys.stderr)
        return 1
    headers, missing = _auth_headers(entry)
    if missing:
        print(f"unset variable(s) in the auth header: {', '.join(missing)}", file=sys.stderr)
        return 1
    try:
        r = probe.check(url, headers)
    except probe.McpHttpError as e:
        print(f"login failed: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"cannot reach {url}: {e}", file=sys.stderr)
        return 1
    srv = r["server"]
    print(f"ok: {srv.get('name', '?')} {srv.get('version', '')}, {r['tools']} tools, {r['ms']} ms")
    if names:
        for n in r["tool_names"]:
            print(f"  {n}")
    return 0


def _connect(s, url: Optional[str], token_stdin: bool, token_var: str) -> int:
    import re
    if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", token_var or ""):
        print("--token-var must be an UPPER_CASE variable name", file=sys.stderr)
        return 2
    entry = _settings.server_entry(s.server)
    url = url or str(entry.get("url") or "") or (_settings.env_value("MMCP_URL") or "")
    if not _settings.endpoint(url):
        print("give the MMCP endpoint with --url, e.g. http://minecraft:8765/mcp", file=sys.stderr)
        return 2
    token = sys.stdin.readline().strip() if token_stdin else getpass.getpass("MMCP token (hidden): ").strip()
    if not token:
        print("no token given", file=sys.stderr)
        return 2
    try:
        r = probe.check(url, {"Authorization": f"Bearer {token}"})
    except probe.McpHttpError as e:
        hint = " (MMCP locks an address out after repeated bad tokens; check the token before retrying)" \
            if e.status in (401, 403, 429) else ""
        print(f"MMCP refused the token: {e}{hint}. Nothing was saved.", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"cannot reach {url}: {e}. Nothing was saved.", file=sys.stderr)
        return 1

    from hermes_cli.config import save_config, save_env_value
    save_env_value(token_var, token)
    del token
    cfg = _settings.load_raw_config()
    new_entry = dict(entry)
    new_entry["url"] = url
    headers = dict(new_entry.get("headers") or {})
    headers["Authorization"] = "Bearer ${" + token_var + "}"
    new_entry["headers"] = headers
    plugins = dict(cfg.get("plugins") or {})
    enabled = list(plugins.get("enabled") or [])
    if "mmcp" not in enabled:
        enabled.append("mmcp")
    save_config({"mcp_servers": {s.server: new_entry}, "plugins": {**plugins, "enabled": enabled}},
                merge_existing=True)
    print(f"ok: token accepted ({r['tools']} tools); saved {token_var} to .env and mcp_servers.{s.server}.")
    _settings.state_dir().joinpath("reconnect.request").write_text(str(time.time()))
    print("asked the running gateway to reconnect; check with: hermes mmcp status "
          "(or restart the container if the gateway is not running)")
    return 0


def _reconnect(s) -> int:
    req = _settings.state_dir() / "reconnect.request"
    before = (_read_state() or {}).get("updated", 0)
    req.write_text(str(time.time()))
    print("reconnect requested; waiting for the gateway's watchdog ...")
    deadline = time.time() + max(30.0, s.interval * 3)
    while time.time() < deadline:
        time.sleep(1.0)
        st = _read_state() or {}
        if not req.exists() and float(st.get("updated") or 0) > before and st.get("last_reason") == "operator request":
            print(f"{st.get('last_result')}; hermes status '{st.get('hermes_status')}', {st.get('tools')} tools")
            return 0 if str(st.get("last_result", "")).startswith("ok") else 1
    print("no answer from the watchdog: is the gateway running with MMCP_WATCHDOG on?", file=sys.stderr)
    return 1
