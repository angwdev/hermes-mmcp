# Running next to a Pterodactyl server

Pterodactyl's Wings runs each game server as a Docker container on the network `pterodactyl_nw`. Run
hermes-mmcp beside it as a plain Compose project, outside the panel, on that network. The example
compose file does this by default.

Hermes then reaches the server container directly, so MMCP's port needs no panel allocation unless
something outside the host has to reach it. The container is named after the server's UUID (`docker ps`
shows it). Put that in `MMCP_URL` with MMCP's port:

```
MMCP_URL=http://<server-uuid>:8765/mcp
MINECRAFT_NETWORK=pterodactyl_nw
```

MMCP's `llm.base-url` is `http://hermes:8642/v1`, since the Hermes container is on the same network.
MMCP's default `http.bind: 0.0.0.0` is fine here, because only the Docker network and allocations you
add can reach it.

A restart from the panel needs nothing on the Hermes side; the [Watchdog](Watchdog) reconnects. An egg
for Hermes would work too, but a Compose project is unaffected by panel changes and keeps `data/` where
you choose.
