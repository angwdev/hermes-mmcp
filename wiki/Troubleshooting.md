# Troubleshooting

Start with `docker exec hermes hermes mmcp status --auth`.

| What you see | Cause | Fix |
|---|---|---|
| `configured: no` | No `mcp_servers.mmcp` and no `MMCP_URL` | Set `MMCP_URL`, or `hermes mmcp connect --url ...` |
| `auth header: missing variable(s): MMCP_TOKEN` | Token not in `data/.env` or the environment | `hermes mmcp connect` |
| `reachable (tcp): False` | Minecraft down, wrong host or port, or not on the same Docker network | Check `MMCP_URL`, `MINECRAFT_NETWORK`, MMCP's `http.port` |
| `login: HTTP 401: ...` | Token wrong or revoked | New token in MMCP, then `hermes mmcp connect` |
| `login: HTTP 429: ...` | MMCP locked this address out after bad tokens | Wait for the lockout to end, then connect with a good token |
| `blocked: config_error` | An unset `${VAR}`, or a URL that is not MCP | Fix the entry, or `hermes mmcp connect` |
| `watchdog: no state yet` | Gateway not running, or `MMCP_WATCHDOG=false` | `docker compose logs hermes` |
| Fewer tools than expected | A module or its target plugin is missing, or the reconnect came too early | `hermes mmcp test --names`; the watchdog rechecks by itself |
| `/agent` answers but never acts | `llm.tool-mode` is not `remote`, API toolsets leave out `mmcp`, or the token's role is too low | Set `tool-mode: remote`, include `mmcp` in `HERMES_API_TOOLSETS`, check the role |
| MMCP says the LLM is unreachable | `llm.base-url` or `llm.api-key` mismatch | From a container on the same network: `curl -H "Authorization: Bearer <API_SERVER_KEY>" http://hermes:8642/v1/models` |
| `reconnect`: no answer from the watchdog | Gateway not running, watchdog off, or MMCP was down at that moment | Check `status`; once MMCP is back the watchdog reconnects |
| `mmcp` missing from `hermes plugins list` | Not running this image | `docker inspect hermes --format '{{.Config.Image}}'` |

Logs: `docker compose logs hermes | grep -E "mmcp|MCP"`. The watchdog logs each reconnect and its
reason, at WARNING when it fails.
