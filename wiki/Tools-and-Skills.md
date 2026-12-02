# Tools and Skills

## MMCP's tools

Every tool from MMCP and its installed modules appears in Hermes as `mcp__mmcp__<tool>`, for example
`mcp__mmcp__server_status` or `mcp__mmcp__worldedit_apply`. See MMCP's
[Tools Reference](https://github.com/angwdev/mmcp/wiki/Tools-Reference) and the
[modules wiki](https://github.com/angwdev/mmcp-modules/wiki).

## Tools added by the image

Two tools in the toolset `mmcp_kit` let the agent find out why MMCP's tools are missing and restore the
link, instead of telling the player the server is unreachable.

| Tool | Arguments | Result |
|---|---|---|
| `mmcp_status` | none | Hermes's status for MMCP (connected, failed, ...), tool count, URL, last error, `needs_auth`, watchdog state. |
| `mmcp_reconnect` | `reason` (optional, for the log) | Reconnects and returns the new status. Refuses when MMCP rejected the token, since only an operator can fix that. |

If you restrict API toolsets, keep `mmcp_kit` and `skills`: `HERMES_API_TOOLSETS=mmcp,mmcp_kit,skills`.
Without `skills` the agent has no `skill_view` and cannot open the two skills below.

## Skills

Plugin skills are read-only and carry the plugin's name as a prefix. Hermes lists them by name in the
system prompt and the model loads one with `skill_view` when it needs it, so they cost little until
used.

`mmcp:mmcp-operator` covers how MMCP's tools are named and grouped, FORBIDDEN errors from tier limits,
rules for in-game requests, working habits (look before changing, specific tools over `command_run`,
bounded edits, `audit_query`), and what to do when tools fail or vanish.

`mmcp:mmcp-builder` covers when to use the `block_*` tools, WorldEdit module tools or `agent_build`,
and a build workflow: anchor, ground check, materials via `registry_search`, layers, verification, undo.

Both live in `plugin/mmcp/skills/`.
