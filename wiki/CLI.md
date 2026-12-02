# CLI: `hermes mmcp`

Run inside the container: `docker exec -it hermes hermes mmcp <command>`. With no command it runs
`status`.

| Command | What it does |
|---|---|
| `status` | Config entry, auth header (set, or which variable is missing), TCP reachability, plugin enabled, `api_server` toolsets, watchdog state. |
| `status --auth` | Also logs in to MMCP and counts tools. |
| `status --json` | The same as JSON (used by `scripts/smoke.sh`). |
| `test [--names]` | Logs in and prints server name, version, tool count and time taken; `--names` lists every tool. |
| `connect [--url URL] [--token-stdin] [--token-var NAME]` | Checks a token against MMCP. If accepted: saves it to `.env` (as `MMCP_TOKEN` by default), writes `mcp_servers.<name>` with the URL and `Authorization: Bearer ${NAME}`, enables the plugin and asks the gateway to reconnect. If refused, saves nothing. |
| `reconnect` | Asks the gateway's watchdog to re-read the config and reconnect, then waits for the answer (30 seconds, or three check intervals if longer). |

`connect` takes the URL from `--url`, else the existing entry, else `MMCP_URL`. The token is never a
command-line argument (shell history, process list): use the hidden prompt or `--token-stdin`.

Exit codes are 0 for success, 1 for a failed check and 2 for a usage error. `status` always exits 0, so
read its output (or `--json`) to judge the link.
