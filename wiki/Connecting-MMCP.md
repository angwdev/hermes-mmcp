# Connecting MMCP

Hermes logs in to MMCP's MCP endpoint with a token to use its tools, and MMCP calls Hermes's API to
answer `/agent`. Both sides need setting up.

## Hermes to MMCP: a token

The token's role decides what Hermes may do in the world. A dedicated `hermes` role is easiest to
manage; define it in MMCP's config first
([example](https://github.com/angwdev/mmcp/wiki/Security-and-Roles#example-a-token-for-an-external-agent-with-full-access)),
then run `/mmcp newtoken role hermes` and hand the token to Hermes:

```sh
docker exec -it hermes hermes mmcp connect          # paste at the hidden prompt
```

`connect` logs in with the token before saving anything. If MMCP refuses it, nothing is saved. If MMCP
accepts it, the token goes into `data/.env` as `MMCP_TOKEN`, `mcp_servers.mmcp` is written to
`data/config.yaml`, and the gateway's watchdog picks up the change without a container restart. (With
`MMCP_WATCHDOG=false`, restart the container.) Check it:

```sh
docker exec hermes hermes mmcp status --auth
```

The `login` line should start with `ok, <n> tools` and the `watchdog` line should show
`hermes status 'connected'`. In a script, pipe the token in:
`printf '%s\n' "$TOKEN" | docker exec -i hermes hermes mmcp connect --token-stdin`. Putting
`MMCP_TOKEN=` in the compose `.env` also works.

## MMCP to Hermes: the LLM

In MMCP's `plugins/MMCP/config.yml`, then `/mmcp reload`:

```yaml
llm:
  enabled: true
  provider: openai
  base-url: http://hermes:8642/v1
  api-key: "<the API_SERVER_KEY from .env>"
  model: hermes-agent
  tool-mode: remote
```

`tool-mode: remote` tells MMCP that Hermes runs its own agent loop and calls MMCP's tools over its own
connection. MMCP only sends the task and relays the answer.

## Test it

In game, ask something that needs a tool, such as `/agent what time is it in this world?`.
`docker compose logs hermes` shows the request. If the agent answers but never acts, see
[Troubleshooting](Troubleshooting).

## Limit what `/agent` can reach

By default an API request may use every Hermes toolset, including the terminal, files and the web.
`/agent` requests carry player-written text, so on a game server add this to `.env` and run
`docker compose up -d`:

```
HERMES_API_TOOLSETS=mmcp,mmcp_kit,skills
```

See [Security](Security).
