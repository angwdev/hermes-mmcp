# Installation

You need Docker with Compose v2 (`linux/amd64` or `linux/arm64`), a Paper server running
[MMCP](https://github.com/angwdev/mmcp/wiki/Installation), and an account with a model provider Hermes
supports. The Hermes container must reach MMCP's port; the same Docker network is simplest.

```sh
mkdir -p /opt/hermes && cd /opt/hermes
curl -fsSLO https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/angwdev/hermes-mmcp/main/.env.example -o .env
chmod 600 .env
```

Fill in `.env`:

| Setting | Value |
|---|---|
| `MMCP_URL` | `http://<minecraft-container-or-host>:<mmcp-port>/mcp`, as seen from inside Docker. MMCP's port is 8765 by default. |
| `API_SERVER_KEY` | A random secret (`openssl rand -hex 32`). MMCP sends it as its API key. |
| `PUID` / `PGID` | Your host user (`id -u`, `id -g`), so `./data` stays yours. |
| `MINECRAFT_NETWORK` | The Minecraft server's Docker network (Pterodactyl: `pterodactyl_nw`). For a server outside Docker, drop the `networks:` parts of the compose file and use the host's address in `MMCP_URL`. |

Leave `MMCP_TOKEN` empty; [Connecting MMCP](Connecting-MMCP) sets it. The compose file publishes the
API on `127.0.0.1:8642` only and limits the container to 4 GB of memory and 2 CPUs.

```sh
docker compose up -d
docker compose logs -f hermes        # watch the boot
docker exec -it hermes hermes setup  # once: choose the model provider and log in
```

The boot log shows the MMCP connection being written:

```
[hermes-mmcp] mcp_servers.mmcp.url -> http://minecraft:8765/mcp
[hermes-mmcp] mcp_servers.mmcp.headers.Authorization -> Bearer ${MMCP_TOKEN}
[hermes-mmcp] MMCP_TOKEN is not set in the environment; it must be in $HERMES_HOME/.env (hermes mmcp connect writes it there)
[hermes-mmcp] plugins.enabled += mmcp
[hermes-mmcp] config.yaml updated
```

The token line is expected until you run `hermes mmcp connect`.

## Switching an existing Hermes container

The image keeps the entrypoint, the `/opt/data` volume and the commands of `nousresearch/hermes-agent`.
Change `image:` to `ghcr.io/angwdev/hermes-mmcp:<version>` and run `docker compose up -d`. An existing
`mcp_servers.mmcp` entry is kept; set `MMCP_URL` only if the environment should own the URL from now
on. To switch back, restore the old image name. The `mcp_servers.mmcp` entry is plain Hermes config and
keeps working.
