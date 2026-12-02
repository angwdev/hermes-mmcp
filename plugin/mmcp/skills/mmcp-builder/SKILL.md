---
name: mmcp-builder
description: Build and edit terrain on a Minecraft server through MMCP - choose between block tools, WorldEdit module tools and the agent's own building, and keep every change undoable.
version: 0.1.0
author: angwdev
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [minecraft, mmcp, building, worldedit]
    category: gaming
---

# MMCP builder

Load `mmcp:mmcp-operator` first if you have not: it explains tool names, tiers and error handling.

## Pick the right tool

| Job | Tool |
|---|---|
| One block, or reading a block | `block_get`, `block_set` |
| A box of one material, replace X with Y in a box | `block_fill` |
| What is in an area (find ores, chests, a material) | `block_scan` |
| Shapes, walls, spheres, copy/move/stack, schematics, patterns, undo | `worldedit_apply` / `worldedit_edit` / `worldedit_query` (WorldEdit module) |
| The in-game agent builds it block by block, visibly, from a plan | `agent_build` (core) |
| Find a structure, biome or point of interest to build near | `world_locate`, `registry_search` |
| Protect the result | `worldguard_*` (WorldGuard module) |

The tool descriptions list the exact arguments; read them instead of guessing.

## Workflow

1. Get the anchor: the player's position and facing (`player_get`), or coordinates the user gave.
   "Here" and "this" in an in-game request mean the asking player's position or the block they
   look at; MMCP puts that in the request's situation data.
2. Check the ground: `block_get`/`block_scan` around the footprint; do not build into water,
   lava or someone else's build without being asked.
3. Validate materials with `registry_search` (block ids like `minecraft:oak_planks`).
4. Plan in layers from the bottom up; keep coordinates explicit and integer.
5. Build in bounded steps (the server caps volume per call). Large jobs: WorldEdit tools, which
   record history, so `undo` works.
6. Verify: scan or get a few key blocks after building and report the real result.
7. Tell the user how to undo (WorldEdit history, or the in-game `/agent undo` for agent tasks).

## Style hints

- Mix materials (logs for frames, planks for walls, stairs/slabs for roofs) and add light sources
  (torches/lanterns) so mobs do not spawn inside.
- Leave a door and a way in. Keep builds aligned to the axes the player faces.
- Prefer small, finished results over a large half-built one.
