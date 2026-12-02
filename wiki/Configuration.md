# Configuration

The image reads these environment variables (compose `.env` or `environment:`). The boot step
`/etc/cont-init.d/03-mmcp-bootstrap` applies them to `data/config.yaml` at every start, and only writes
when something differs. Everything else is ordinary Hermes configuration (`hermes config`, `config.yaml`).

## MMCP link

| Variable | Default | Effect |
|---|---|---|
| `MMCP_URL` | none | Sets `mcp_servers.<name>.url`. Also adds `headers.Authorization: Bearer ${MMCP_TOKEN}` if no Authorization header exists (a custom header is kept). Unset = the config entry is left alone. |
| `MMCP_TOKEN` | none | The bearer token. Prefer `hermes mmcp connect`, which stores it in `data/.env`. |
| `MMCP_SERVER_NAME` | `mmcp` | Name of the MCP server entry; tools are named `mcp__<name>__<tool>`. |
| `MMCP_TOOL_TIMEOUT` | Hermes default (300) | `mcp_servers.<name>.timeout`, seconds per tool call. |

## Plugin and toolsets

| Variable | Default | Effect |
|---|---|---|
| `HERMES_MMCP_PLUGIN` | `true` | Adds `mmcp` to `plugins.enabled`. If you disabled it (`hermes plugins disable mmcp`), that wins. |
| `HERMES_API_TOOLSETS` | unset | Comma list written to `platform_toolsets.api_server`. `mmcp,mmcp_kit` = only MMCP tools for API requests. `default` = remove the override. Unset = not touched. |

## Watchdog

| Variable | Default | Range | Effect |
|---|---|---|---|
| `MMCP_WATCHDOG` | `true` | | Run the [Watchdog](Watchdog) in the gateway process. |
| `MMCP_WATCHDOG_INTERVAL` | `10` | 2-300 | Seconds between checks. |
| `MMCP_RECONNECT_GRACE` | `20` | 0-600 | Seconds MMCP must be reachable before a reconnect. |
| `MMCP_RECONNECT_MAX_ATTEMPTS` | `6` | 1-100 | Failed reconnects in a row before giving up until the next outage. |

The same watchdog settings can live in config.yaml instead (environment wins):

```yaml
plugins:
  entries:
    mmcp:
      settings: {interval: 10, grace: 20, max_attempts: 6, watchdog: true, server: mmcp}
```

## Image defaults

| Variable | Value |
|---|---|
| `API_SERVER_ENABLED` | `true` |
| `API_SERVER_HOST` | `0.0.0.0` |
| `API_SERVER_PORT` | `8642` |
| command | `gateway run` |

Set `API_SERVER_KEY` before exposing the port beyond the Docker network.
