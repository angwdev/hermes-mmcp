# Connecting MMCP

Two links are needed: Hermes → MMCP (MCP tools) and MMCP → Hermes (the LLM API).

## 1. Hermes → MMCP: a token

In MMCP, make a token whose role decides what Hermes may do. A dedicated role is easiest to manage:

```
/mmcp newtoken role hermes
```

(See [Security and Roles](https://github.com/angwdev/mmcp/wiki/Security-and-Roles) in the MMCP wiki for
tiers and roles.) Then give it to Hermes:

```sh
docker exec -it hermes hermes mmcp connect          # paste at the hidden prompt
```

`connect` logs in to MMCP with the token first and saves it only if MMCP accepts it: a typo never
reaches MMCP's bad-token lockout more than once. It writes `MMCP_TOKEN` to `data/.env` and
`mcp_servers.mmcp` to `data/config.yaml`, then asks the running gateway to connect at once (no
restart). Check:

```sh
docker exec hermes hermes mmcp status --auth
#  login           : ok, 133 tools, mmcp 0.2.0 (24 ms)
#  watchdog        : ...; hermes status 'connected', 137 tools ...
```

To script it: `printf '%s\n' "$TOKEN" | docker exec -i hermes hermes mmcp connect --token-stdin`.

Alternatively put `MMCP_TOKEN=` in the compose `.env`.

## 2. MMCP → Hermes: the LLM

In MMCP's `plugins/MMCP/config.yml`:

```yaml
llm:
  provider: openai
  base-url: http://hermes:8642/v1
  api-key: "<the API_SERVER_KEY from .env>"
  model: hermes-agent
  tool-mode: remote
```

`tool-mode: remote` matters: Hermes executes tools on its own side (through the MCP link above) and
does not return tool calls to MMCP. Run `/mmcp reload`.

## 3. Test

In game: `/agent what time is it in this world?` The answer should come from a `server_status` or
`world_get` call. `docker compose logs hermes` shows the request.

## Limiting what `/agent` can reach (recommended)

By default a Hermes API request can use every Hermes toolset, including terminal, files and the web.
Requests from `/agent` contain player-written text, so on a game server limit them:

```
HERMES_API_TOOLSETS=mmcp,mmcp_kit
```

in `.env`, then `docker compose up -d`. See [Security](Security).
