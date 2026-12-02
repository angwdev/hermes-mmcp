# Installation

## Requirements

- Docker with Compose v2, on `linux/amd64` or `linux/arm64`.
- A Minecraft (Paper) server running [MMCP](https://github.com/angwdev/mmcp/wiki/Installation), with its
  MCP endpoint reachable from the Hermes container (same Docker network is simplest).
- An account with a model provider Hermes supports (Anthropic, OpenAI, OpenRouter, Nous Portal, local
  models, ...). Hermes handles the login; see the Hermes docs.
- About 1-2 GB of RAM for Hermes (the example compose file caps it at 4 GB).

## Steps

```sh
mkdir -p /opt/hermes && cd /opt/hermes
curl -fsSLO https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/.env.example -o .env
chmod 600 .env
```

Edit `.env`:

| Setting | Value |
|---|---|
| `MMCP_URL` | `http://<minecraft-container-or-host>:<mmcp-port>/mcp` as seen from inside Docker |
| `API_SERVER_KEY` | a random secret (`openssl rand -hex 32`); MMCP sends it as its API key |
| `PUID` / `PGID` | your host user (`id -u`, `id -g`), so `./data` stays yours |
| `MINECRAFT_NETWORK` | the Docker network of the Minecraft server (Pterodactyl: `pterodactyl_nw`) |

Leave `MMCP_TOKEN` empty for now; [Connecting MMCP](Connecting-MMCP) sets it.

```sh
docker compose up -d
docker compose logs -f hermes        # wait for "Hermes Gateway Starting"
docker exec -it hermes hermes setup  # choose the model provider and log in (once)
```

The boot log shows the MMCP wiring:

```
[hermes-mmcp] mcp_servers.mmcp.url -> http://minecraft:8765/mcp
[hermes-mmcp] mcp_servers.mmcp.headers.Authorization -> Bearer ${MMCP_TOKEN}
[hermes-mmcp] plugins.enabled += mmcp
[hermes-mmcp] config.yaml updated
```

## Switching an existing Hermes container

The image is a drop-in replacement for `nousresearch/hermes-agent`: same entrypoint, same `/opt/data`
volume, same commands. Change `image:` to `ghcr.io/angwdev/hermes-mmcp:<version>` and run
`docker compose up -d`. An existing `mcp_servers.mmcp` entry is kept; set `MMCP_URL` only if you want the
environment to own the URL. To go back, put the old image name back: the plugin is then simply absent,
and `plugins.enabled: [mmcp]` is ignored.
