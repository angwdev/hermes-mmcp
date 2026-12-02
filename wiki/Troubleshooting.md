# Troubleshooting

Start with `docker exec hermes hermes mmcp status --auth`.

| Symptom | Cause | Fix |
|---|---|---|
| `configured: no` | No `mcp_servers.mmcp` and no `MMCP_URL` | Set `MMCP_URL`, or `hermes mmcp connect --url ...` |
| `auth header: missing variable(s): MMCP_TOKEN` | Token not in `data/.env` or the environment | `hermes mmcp connect` |
| `reachable (tcp): False` | Minecraft server down, wrong host/port, or not on the same Docker network | Check `MMCP_URL`, `MINECRAFT_NETWORK`, MMCP's port in its config |
| `login: HTTP 401` | Token wrong or revoked | New token in MMCP, `hermes mmcp connect` |
| `login: HTTP 429 ... locked out` | Too many bad tokens from this address | Wait for MMCP's lockout to expire, then connect with a good token |
| `blocked: config_error` | An unset `${VAR}` or a URL that is not MCP | Fix the entry; `hermes mmcp connect` |
| Watchdog `no state yet` | Gateway not running, or `MMCP_WATCHDOG=false` | `docker compose logs hermes` |
| Fewer tools than expected | A module or its target plugin is missing on the server; or the reconnect came too early | `hermes mmcp test --names`; the watchdog re-checks once by itself |
| `/agent` answers but never acts | MMCP `llm.tool-mode` is not `remote`, or API toolsets exclude `mmcp` | Set `tool-mode: remote`; include `mmcp` in `HERMES_API_TOOLSETS` |
| MMCP says the LLM is unreachable | `llm.base-url` / `api-key` mismatch | `curl -H "Authorization: Bearer $API_SERVER_KEY" http://hermes:8642/v1/models` from the MMCP container's network |
| `mmcp` missing from `hermes plugins list` | Not running this image | `docker inspect hermes --format '{{.Config.Image}}'` |

Logs: `docker compose logs hermes | grep -E "mmcp|MCP"`. The watchdog logs every reconnect with its
reason, at INFO when it succeeds and WARNING when it fails.
