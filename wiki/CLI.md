# CLI: `hermes mmcp`

Run inside the container: `docker exec -it hermes hermes mmcp <command>`.

| Command | What it does |
|---|---|
| `status` | Config entry, auth header (set / missing variable), TCP reachability, plugin enabled, `api_server` toolsets, watchdog state. |
| `status --auth` | Also logs in to MMCP and counts tools. |
| `status --json` | The same as JSON (used by `scripts/smoke.sh`). |
| `test [--names]` | Logs in (initialize + tools/list), prints server name, version, tool count; `--names` lists every tool. |
| `connect [--url URL] [--token-stdin] [--token-var NAME]` | Checks a token against MMCP; on success saves it to `.env` (`MMCP_TOKEN` by default) and writes `mcp_servers.<name>` (url + `Authorization: Bearer ${NAME}`), enables the plugin, and asks the running gateway to connect. On failure nothing is saved. |
| `reconnect` | Asks the gateway's watchdog to re-read the config and reconnect now; waits for the answer. |

Notes:

- The token is never accepted as a command-line argument (it would land in shell history and the
  process list). Use the hidden prompt, or `--token-stdin` from a pipe.
- `test` and `status --auth` open a short MCP session and close it again (MMCP limits concurrent sessions).
- Exit codes: 0 ok, 1 failed check, 2 usage error.
