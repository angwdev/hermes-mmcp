# hermes-mmcp

[MMCP](https://github.com/angwdev/mmcp) can send in-game `/agent` requests to
[Hermes Agent](https://github.com/NousResearch/hermes-agent), which acts in the world through MMCP's
MCP tools. With stock Hermes you wire that MCP connection by hand, and every Minecraft restart breaks
it: Hermes retries while MMCP is still down, then parks the connection and probes again only after 5
minutes. Until then `/agent` has no MMCP tools, so you end up restarting Hermes after every restart.

This image is the official `nousresearch/hermes-agent` image plus a small plugin and a boot step. The
container writes the MCP connection from `MMCP_URL` and a token on every start, and a watchdog
reconnects once MMCP is back and has registered its tools. On our test server all 137 tools were back
86 seconds after the restart began, with nobody touching Hermes.

```
 player: /agent build a small oak cabin here
    |
    v
 MMCP (Paper plugin) --- OpenAI-compatible API ---> hermes-mmcp :8642
    ^                                                  |
    +---------- MCP over HTTP (bearer token) <---------+   mcp__mmcp__* tools
```

It also adds a `hermes mmcp` command (`status`, `test`, `connect`, `reconnect`; `connect` checks a
token against MMCP before saving it), two agent tools for checking and restoring the link
(`mmcp_status`, `mmcp_reconnect`), two skills (`mmcp:mmcp-operator`, `mmcp:mmcp-builder`), an option to
keep `/agent` requests away from Hermes's terminal and files, and a Docker health check.

The base is Hermes v0.23.6, pinned by digest. Images: `ghcr.io/angwdev/hermes-mmcp`, for `linux/amd64`
and `linux/arm64`.

## Quick start

```sh
mkdir hermes && cd hermes
curl -fsSLO https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/.env.example -o .env
$EDITOR .env                                  # MMCP_URL, API_SERVER_KEY, PUID/PGID, network
docker compose up -d
docker exec -it hermes hermes setup           # once: choose a model provider and log in
docker exec -it hermes hermes mmcp connect    # paste the token from /mmcp newtoken role hermes
docker exec -it hermes hermes mmcp status --auth
```

Then point MMCP at Hermes in `plugins/MMCP/config.yml` and run `/mmcp reload`:

```yaml
llm:
  enabled: true
  provider: openai
  base-url: http://hermes:8642/v1     # the container name on the shared Docker network
  api-key: "<API_SERVER_KEY>"
  model: hermes-agent
  tool-mode: remote                   # Hermes calls MMCP's tools itself
```

The [wiki](https://github.com/angwdev/hermes-mmcp/wiki) has the details.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `MMCP_URL` | | MMCP endpoint, e.g. `http://minecraft:8765/mcp`. Written to `mcp_servers.<name>.url` at every start. |
| `MMCP_TOKEN` | | Bearer token. Or leave it empty and run `hermes mmcp connect`, which stores it in `data/.env`. |
| `MMCP_SERVER_NAME` | `mmcp` | Name of the `mcp_servers` entry (tool prefix `mcp__<name>__`). |
| `MMCP_TOOL_TIMEOUT` | Hermes default (300) | Seconds per MMCP tool call. Applied only when `MMCP_URL` is set. |
| `HERMES_API_TOOLSETS` | unchanged | `platform_toolsets.api_server`. `mmcp,mmcp_kit,skills` = MMCP's tools, the link tools and skills only; `default` removes the override. |
| `HERMES_MMCP_PLUGIN` | `true` | Enable the plugin at boot. A `plugins.disabled` entry still wins. |
| `MMCP_WATCHDOG` | `true` | Run the reconnect watchdog in the gateway. |
| `MMCP_WATCHDOG_INTERVAL` | `10` | Seconds between checks (2 to 300). |
| `MMCP_RECONNECT_GRACE` | `20` | Seconds MMCP's port must be up before a reconnect (0 to 600). |
| `MMCP_RECONNECT_MAX_ATTEMPTS` | `6` | Failed reconnects in a row before the watchdog stops retrying on its own (1 to 100). |
| `API_SERVER_KEY` | | Key for Hermes's API server; MMCP's `llm.api-key` must match. |

Everything else is plain Hermes configuration.

## Security

The watchdog probes MMCP with a bare TCP connect that carries no token, so it can never count as a
failed login in MMCP's lockout, and it never retries a token MMCP rejected. `/agent` text is written by
players: give Hermes an MMCP role no higher than you want players to reach through it, and set
`HERMES_API_TOOLSETS=mmcp,mmcp_kit,skills` so a crafted message cannot reach Hermes's terminal, files or keys.

## Building

```sh
pip install pytest && pytest -q tests         # unit tests, no Docker needed
docker build -t hermes-mmcp:dev .
scripts/smoke.sh <container>                  # checks a running container
scripts/bump-hermes.sh [vX.Y.Z]               # move to a newer Hermes release
```

`plugin/mmcp/` is an ordinary Hermes plugin. It also works in a plain Hermes install as
`~/.hermes/plugins/mmcp/`, enabled with `hermes plugins enable mmcp`.

## Related

- [MMCP](https://github.com/angwdev/mmcp), the Paper plugin ([wiki](https://github.com/angwdev/mmcp/wiki))
- [MMCP modules](https://github.com/angwdev/mmcp-modules), tools for WorldEdit, WorldGuard, Citizens, LuckPerms and 19 more plugins ([wiki](https://github.com/angwdev/mmcp-modules/wiki))
- [Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research (MIT)

## License

MIT. Hermes Agent is MIT-licensed by Nous Research. This project is not affiliated with Nous Research.
