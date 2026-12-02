# Tools and Skills

## MMCP's tools

Everything MMCP and its installed modules offer appears in Hermes as `mcp__mmcp__<tool>`, for example
`mcp__mmcp__server_status` or `mcp__mmcp__worldedit_apply`. With 100+ tools Hermes defers most of them
behind `tool_search`; MMCP writes the first sentence of each description for that search. The full
list: [MMCP Tools Reference](https://github.com/angwdev/mmcp/wiki/Tools-Reference) and the
[module pages](https://github.com/angwdev/mmcp-modules/wiki).

## Tools added by the image (toolset `mmcp_kit`)

| Tool | Arguments | Result |
|---|---|---|
| `mmcp_status` | none | `hermes_status` (connected / failed / ...), tool count, URL, error, `needs_auth`, watchdog state |
| `mmcp_reconnect` | `reason` (optional) | Reconnects now and returns the new status. Refuses when the token was rejected (only an operator can fix that). |

They let the agent answer "why can't you build?" truthfully and recover a dropped link itself.
Include `mmcp_kit` when you restrict API toolsets: `HERMES_API_TOOLSETS=mmcp,mmcp_kit`.

## Skills

Plugin skills are read-only, namespaced, and listed to the model by name; the text loads only when
the model asks for it (`skill_view`), so they cost almost nothing until used.

| Skill | Content |
|---|---|
| `mmcp:mmcp-operator` | Tool naming and families, tiers and FORBIDDEN errors, in-game request rules, working habits (look before changing, specific tools over `command_run`, bounded edits, audit), what to do when tools fail or vanish. |
| `mmcp:mmcp-builder` | Choosing between `block_*`, WorldEdit module tools and `agent_build`; anchor, ground check, materials via `registry_search`, layered building, verification, undo. |
