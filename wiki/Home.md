# hermes-mmcp

**hermes-mmcp** is a Docker image of [Hermes Agent](https://github.com/NousResearch/hermes-agent) with
[MMCP](https://github.com/angwdev/mmcp) integration built in. It is meant to be the LLM behind MMCP's
in-game `/agent`: MMCP sends each player request to Hermes's OpenAI-compatible API, and Hermes acts in
the world through MMCP's MCP tools.

```
player ──/agent──▶ MMCP (Paper plugin) ──HTTP /v1/chat/completions──▶ hermes-mmcp
                     ▲                                                   │
                     └──────────── MCP over HTTP (bearer token) ◀────────┘
```

## What the image adds to stock Hermes

| Feature | Page |
|---|---|
| Reconnect watchdog: the MMCP link comes back by itself after a Minecraft restart | [Watchdog](Watchdog) |
| `MMCP_URL` / `MMCP_TOKEN` environment wiring at every boot | [Configuration](Configuration) |
| `hermes mmcp status / test / connect / reconnect` | [CLI](CLI) |
| `mmcp_status`, `mmcp_reconnect` tools and two MMCP skills | [Tools and Skills](Tools-and-Skills) |
| Optional restriction of `/agent` requests to MMCP tools | [Security](Security) |

## Start here

1. [Installation](Installation): compose file, first boot, model login.
2. [Connecting MMCP](Connecting-MMCP): token, MMCP's `llm:` section, first `/agent` test.
3. [Troubleshooting](Troubleshooting) when something does not connect.

Other pages: [Pterodactyl](Pterodactyl), [Upgrading](Upgrading), [Development](Development).

## Related wikis

- [MMCP wiki](https://github.com/angwdev/mmcp/wiki): the Paper plugin, its tools, roles and `/agent`.
- [MMCP modules wiki](https://github.com/angwdev/mmcp-modules/wiki): WorldEdit, WorldGuard, Citizens and
  20 more plugin integrations.
