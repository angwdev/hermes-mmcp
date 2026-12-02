# hermes-mmcp

hermes-mmcp is a Docker image for running [Hermes Agent](https://github.com/NousResearch/hermes-agent)
as the brain of MMCP's in-game `/agent`. MMCP sends each player request to Hermes's OpenAI-compatible
API, and Hermes acts in the world through MMCP's MCP tools.

```
player --/agent--> MMCP (Paper plugin) --HTTP /v1/chat/completions--> hermes-mmcp
                     ^                                                    |
                     +------------- MCP over HTTP (bearer token) <--------+
```

Stock Hermes can do this too, but you wire the MCP connection by hand, and after each Minecraft restart
the connection stays parked for 5 minutes or more unless you restart Hermes. This image sets the
connection up from two environment variables and reconnects by itself ([Watchdog](Watchdog)). It also
adds a [CLI](CLI) for checking the link, [tools and skills](Tools-and-Skills) for the agent, and a way to
keep `/agent` away from Hermes's terminal and files ([Security](Security)).

To get started, follow [Installation](Installation) and then [Connecting MMCP](Connecting-MMCP).
[Troubleshooting](Troubleshooting) lists the usual problems and [Configuration](Configuration) every
setting. On a Pterodactyl host, read [Pterodactyl](Pterodactyl) before you fill in `MMCP_URL`.
[Upgrading](Upgrading) and [Development](Development) cover the rest.

Related: the [MMCP wiki](https://github.com/angwdev/mmcp/wiki) (the Paper plugin, its tools, roles and
`/agent`) and the [MMCP modules wiki](https://github.com/angwdev/mmcp-modules/wiki) (WorldEdit,
WorldGuard, Citizens and 20 more plugin integrations).
