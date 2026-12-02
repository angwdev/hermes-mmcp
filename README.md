# hermes-mmcp

[Hermes Agent](https://github.com/NousResearch/hermes-agent) with [MMCP](https://github.com/angwdev/mmcp)
built in: one container that serves as the LLM for MMCP's in-game `/agent`, and reaches back into the
Minecraft server through MMCP's 100+ MCP tools.

```
 player: /agent build a small oak cabin here
   │
   ▼
 MMCP (Paper plugin) ──OpenAI-compatible API──▶ hermes-mmcp :8642
   ▲                                               │
   └──────────── MCP (streamable HTTP, token) ◀────┘  mcp__mmcp__* tools
```

It is the official `nousresearch/hermes-agent` image (pinned by version and digest) plus:

| Added | What it does |
|---|---|
| **Reconnect watchdog** | When the Minecraft server restarts, stock Hermes parks the MCP connection and re-probes only every 5 minutes, backing off to an hour. The watchdog sees MMCP's port come back and reconnects about 20 s later, then checks that every module's tools arrived. No more "restart Hermes after every server restart". |
| **Boot-time wiring** | `MMCP_URL` / `MMCP_TOKEN` in the environment become the `mcp_servers.mmcp` entry on every start. The token is referenced as `${MMCP_TOKEN}`, never copied into config.yaml. |
| **`hermes mmcp` command** | `status`, `test`, `connect` (checks a token before saving it, so a typo cannot trip MMCP's lockout), `reconnect`. |
| **Agent tools** | `mmcp_status` and `mmcp_reconnect` (toolset `mmcp_kit`), so the agent can diagnose a dropped link instead of telling the player "the server is unreachable". |
| **Skills** | `mmcp:mmcp-operator` (finding tools, tiers, safe habits, error recovery) and `mmcp:mmcp-builder` (block tools vs WorldEdit vs `agent_build`, build workflow). Loaded only when needed. |
| **Optional lock-down** | `HERMES_API_TOOLSETS=mmcp,mmcp_kit` limits `/agent` requests to MMCP's tools: no terminal, files or browser for text that came from players. |
| **Health check** | Docker `HEALTHCHECK` on the API server's `/health`. |

Images: `ghcr.io/angwdev/hermes-mmcp` for `linux/amd64` and `linux/arm64`.

## Quick start

```sh
mkdir hermes && cd hermes
curl -fsSLO https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/.env.example -o .env
$EDITOR .env                                  # MMCP_URL, API_SERVER_KEY, PUID/PGID, network
docker compose up -d
docker exec -it hermes hermes setup           # once: choose a model provider and log in
docker exec -it hermes hermes mmcp connect    # paste the token from `/mmcp newtoken role hermes`
docker exec -it hermes hermes mmcp status --auth
```

Then, in MMCP's `config.yml`:

```yaml
llm:
  provider: openai
  base-url: http://hermes:8642/v1     # the container name on the shared Docker network
  api-key: "<API_SERVER_KEY>"
  model: hermes-agent
  tool-mode: remote                   # Hermes runs the tools itself, through MMCP's MCP endpoint
```

and `/mmcp reload`. Full guide: [the wiki](https://github.com/angwdev/hermes-mmcp/wiki).

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `MMCP_URL` | | MMCP endpoint, e.g. `http://minecraft:8765/mcp`. Sets `mcp_servers.<name>.url` at every start. |
| `MMCP_TOKEN` | | Bearer token. Or leave it out and run `hermes mmcp connect` (stores it in `data/.env`). |
| `MMCP_SERVER_NAME` | `mmcp` | Name of the `mcp_servers` entry (tool prefix `mcp__<name>__`). |
| `MMCP_TOOL_TIMEOUT` | Hermes default | Seconds per MMCP tool call. |
| `HERMES_API_TOOLSETS` | unchanged | `platform_toolsets.api_server`. `mmcp,mmcp_kit` = MMCP only; `default` = remove the override. |
| `HERMES_MMCP_PLUGIN` | `true` | Enable the plugin at boot (a `plugins.disabled` entry always wins). |
| `MMCP_WATCHDOG` | `true` | Run the reconnect watchdog in the gateway. |
| `MMCP_WATCHDOG_INTERVAL` | `10` | Seconds between checks (2-300). |
| `MMCP_RECONNECT_GRACE` | `20` | Seconds MMCP's port must be up before reconnecting (MMCP registers tools after it opens the port). |
| `MMCP_RECONNECT_MAX_ATTEMPTS` | `6` | Failed reconnects in a row before the watchdog stops trying (an outage resets it). |
| `API_SERVER_KEY` | | Required for the API server; MMCP's `llm.api-key`. |

Everything Hermes itself supports still works: this image only adds to it.

## Security notes

- The watchdog's checks are bare TCP connects: they carry no token, so they can never count as a
  failed login in MMCP's lockout. It never retries a connection that failed with 401/403, a lockout,
  or an unset token variable: fix those with `hermes mmcp connect`.
- `hermes mmcp connect` reads the token from a hidden prompt or stdin, never from the command line,
  and saves it only after MMCP accepted it.
- `/agent` text comes from players. Give Hermes an MMCP role no higher than you want players to reach
  through it, and consider `HERMES_API_TOOLSETS=mmcp,mmcp_kit` so a crafted message cannot reach
  Hermes's terminal, files or keys.

## Building

```sh
pip install pytest && pytest -q tests         # unit tests (no Docker needed)
docker build -t hermes-mmcp:dev .
scripts/smoke.sh <container>                  # against a running container
scripts/bump-hermes.sh [vX.Y.Z]               # move to a newer Hermes release
```

The plugin source is `plugin/mmcp/` (a standard Hermes plugin: `plugin.yaml` + `register(ctx)`); it can
also be dropped into any Hermes install as `~/.hermes/plugins/mmcp/` and enabled with
`hermes plugins enable mmcp`.

## Related

- [MMCP](https://github.com/angwdev/mmcp): the Paper plugin ([wiki](https://github.com/angwdev/mmcp/wiki))
- [MMCP modules](https://github.com/angwdev/mmcp-modules): tools for WorldEdit, WorldGuard, Citizens, LuckPerms and 19 more
- [Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research (MIT)

## License

MIT. Hermes Agent is MIT-licensed by Nous Research; this project is not affiliated with Nous Research.
