# Configuration

Set these in the compose `.env` or under `environment:`. The boot step
(`/etc/cont-init.d/03-mmcp-bootstrap`) applies them to `data/config.yaml` on every start, writes only
when something differs, and never stops the container from starting. Everything else is ordinary Hermes
configuration.

## MMCP link

| Variable | Default | Effect |
|---|---|---|
| `MMCP_URL` | none | Sets `mcp_servers.<name>.url`, and adds `Authorization: Bearer ${MMCP_TOKEN}` if the entry has no Authorization header (your own header is kept). Unset: the entry is left alone. |
| `MMCP_TOKEN` | none | The bearer token. `hermes mmcp connect` stores it in `data/.env` instead. |
| `MMCP_SERVER_NAME` | `mmcp` | Name of the MCP server entry; tools are named `mcp__<name>__<tool>`. |
| `MMCP_TOOL_TIMEOUT` | Hermes default (300) | `mcp_servers.<name>.timeout`, seconds per tool call. Only applied together with `MMCP_URL`. |

An entry you disabled in config.yaml stays disabled.

## Plugin and toolsets

| Variable | Default | Effect |
|---|---|---|
| `HERMES_MMCP_PLUGIN` | `true` | Adds `mmcp` to `plugins.enabled` unless it is in `plugins.disabled`. `false` only stops the boot step from enabling it; use `hermes plugins disable mmcp` to turn it off. |
| `HERMES_API_TOOLSETS` | unset | Comma list for `platform_toolsets.api_server`. `mmcp,mmcp_kit,skills` = only MMCP's tools, the link tools and skills for API requests. `default` removes the override. Unset or empty: not touched. |

## Watchdog

| Variable | Default | Range | Effect |
|---|---|---|---|
| `MMCP_WATCHDOG` | `true` | | Run the [Watchdog](Watchdog) in the gateway process. |
| `MMCP_WATCHDOG_INTERVAL` | `10` | 2-300 | Seconds between checks. |
| `MMCP_RECONNECT_GRACE` | `20` | 0-600 | Seconds MMCP must be reachable before a reconnect. |
| `MMCP_RECONNECT_MAX_ATTEMPTS` | `6` | 1-100 | Failed reconnects in a row before it stops retrying on its own. |

Out-of-range values are clamped. The same settings can go in config.yaml; the environment wins:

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
