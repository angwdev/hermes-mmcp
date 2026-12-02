---
name: mmcp-operator
description: Run a Minecraft (Paper) server through MMCP's MCP tools - find the right tool, respect tiers, act safely, recover from errors.
version: 0.1.0
author: angwdev
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [minecraft, mmcp, mcp, server-admin]
    category: gaming
---

# MMCP operator

MMCP is a Paper plugin that exposes a Minecraft server as an MCP server. Hermes reaches it as the
MCP server `mmcp`; its tools are named `mcp__mmcp__<tool>` (for example `mcp__mmcp__server_status`).
Optional MMCP modules add tools for other plugins (WorldEdit, WorldGuard, Citizens, LuckPerms,
CoreProtect, Essentials, MyPet, Denizen, ...): only the modules installed on the server show up.

## Finding a tool

- MMCP has 100+ tools; Hermes may list them lazily. Search by what you want to do
  (`tool_search` "teleport player", "fill blocks", "region flag") instead of guessing names.
- Tool families: `server_*` (status, logs), `player_*`, `world_*` (get/set/locate), `block_*`
  (get/set/fill/scan), `entity_*`, `inventory_*`, `chat_send`, `command_run`/`command_search`,
  `scoreboard_*`/`team_*`, `registry_search` (valid ids for blocks, items, entities, biomes, POIs),
  `audit_query`, `file_*`, `agent_*` (the in-game NPC agent's body), and module families
  (`worldedit_*`, `worldguard_*`, `npc_*`/`citizens_*`, `luckperms_*`, `coreprotect_*`, ...).
- When an id is uncertain (a block, item or biome name), check it with `registry_search` first.

## Tiers and permissions

Every MMCP tool has a tier: READ (looks only), WRITE (changes the world or players) or ADMIN
(server-wide or stored commands). The token Hermes uses has a role with a maximum tier. A call
above it fails with FORBIDDEN: say so plainly; do not retry the same call or route around it
with `command_run`.

In-game requests (MMCP's `/agent`) carry the asking player. MMCP limits what those tasks may touch
(their own things, their own surroundings) unless the operator configured otherwise. Follow the
system prompt MMCP sends with each request; it has the player's name, position and the rules.

## Working habits

1. Look before you change: read state (`player_get`, `block_get`, `world_get`, a `*_query`) first.
2. Prefer the specific tool over `command_run`; the specific tools validate input, report what
   changed, and are audited with structured arguments.
3. Keep edits bounded: fill/scan tools have size limits set by the server; split big jobs.
4. Report what actually happened from the tool result, not what you intended.
5. For anything destructive or server-wide (kicks, bans, rollbacks, large fills, region removal),
   state what you are about to do in one line first when a human is in the loop.
6. `audit_query` shows recent MMCP actions: use it to answer "who/what changed this".

## When tools fail or vanish

- All `mcp__mmcp__*` tools missing, or "not connected" errors: call `mmcp_status`. If the link is
  down and the port is up, call `mmcp_reconnect` once. If the port is down, the Minecraft server is
  restarting or stopped: tell the user and stop; the watchdog reconnects on its own when it is back.
- `needs_auth` / 401 / 403 in `mmcp_status`: the token was revoked or is wrong. Only an operator
  can fix it (`hermes mmcp connect`). Do not retry: repeated bad tokens lock the address out.
- `429 locked out`: wait; MMCP is rate limiting this address.
- A module tool missing (say `worldedit_*`): that module or its target plugin is not installed.
