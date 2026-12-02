# Running next to a Pterodactyl server

Pterodactyl (Wings) runs each game server as a Docker container on the network `pterodactyl_nw`.
Run hermes-mmcp as a plain Compose project on the same host, outside the panel, and join that network.

1. MMCP's port: give the server an extra allocation for MMCP's port (default 8765) only if clients
   outside the host need it. Hermes does not: on `pterodactyl_nw` it reaches the server container
   directly.
2. The server container's name is its UUID (the long id in the panel's URL / Wings). Use it in
   `MMCP_URL`:

   ```
   MMCP_URL=http://<server-uuid>:8765/mcp
   MINECRAFT_NETWORK=pterodactyl_nw
   ```

3. MMCP's `llm.base-url` is `http://hermes:8642/v1` (the Hermes container name, also on `pterodactyl_nw`).
4. MMCP binds its endpoint according to `http.bind` in its config.yml; `0.0.0.0` inside the container is
   fine because only the Docker network and allocations expose it.

After a Minecraft restart from the panel, nothing needs doing on the Hermes side: the
[Watchdog](Watchdog) reconnects.

A Pterodactyl egg for Hermes itself is possible but not needed; a Compose project survives panel
changes and keeps `data/` on a path you choose.
