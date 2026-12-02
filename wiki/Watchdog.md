# Watchdog

## The problem

Hermes keeps one MCP connection to MMCP. When the Minecraft server restarts, the connection dies.
Stock Hermes retries five times within seconds (MMCP is still down), then **parks** the server: its
tools disappear and it re-probes after 5 minutes, doubling up to an hour. Until then every `/agent`
request runs without MMCP tools. A second trap: MMCP opens its port before every module has registered
its tools, so a reconnect that lands too early sees a short tool list.

## What the watchdog does

It runs as a thread inside the gateway process (`hermes gateway run`), every `MMCP_WATCHDOG_INTERVAL`
seconds (10):

1. **Probe** MMCP's host and port. The probe connects and sends nothing, then waits 0.6 s: a live
   server keeps the idle connection open; Docker's port proxy closes it at once when the container
   behind it is down. No HTTP request means no token is needed, so the probe can never count toward
   MMCP's failed-login lockout.
2. **Outage seen, then back for `MMCP_RECONNECT_GRACE` seconds (20)**: force a reconnect, even when
   Hermes still believes it is connected (its session belonged to the old server process).
3. **Port up but Hermes says failed/parked**: reconnect, backing off (10 s, 20 s, 40 s, ... max 5 min),
   at most `MMCP_RECONNECT_MAX_ATTEMPTS` (6) times in a row.
4. **After each successful reconnect**, it looks again once the grace period has passed. If fewer
   tools are loaded than the most it has seen, it reconnects again (twice at most; after that the new
   count is accepted, e.g. a module was removed).
5. **Never retries** when the failure is a rejected token (401/403, Hermes `needs_auth`), a lockout
   (429), or a configuration error (an unset `${MMCP_TOKEN}`, a URL that is not MCP). It shows
   `blocked` in `hermes mmcp status` until you fix it with `hermes mmcp connect`.

Measured on a test server (Paper 26.3, 23 modules): stock Hermes parked the link 19 s into the restart
and would have re-probed only after 5 minutes. With the watchdog: outage seen after 14 s, MMCP's port
back after 55 s, reconnect 20 s later (the grace period), all 137 tools loaded 86 s after the restart
began.

## State and manual control

The watchdog writes `data/mmcp/watchdog.json` after every check; `hermes mmcp status` reads it.

`hermes mmcp reconnect` drops `data/mmcp/reconnect.request`; at the next check the watchdog re-reads
`mcp_servers.mmcp` (new URL or token), reconnects and reports the result. The agent's `mmcp_reconnect`
tool does the same from inside a conversation.

## Turning it off

`MMCP_WATCHDOG=false`. Hermes then behaves as stock: after a Minecraft restart run
`docker compose restart hermes` or wait for its self-probe.

## How it hooks into Hermes

Hermes has no plugin API for reviving a parked MCP server, so the watchdog calls the same internal
functions Hermes's own reload uses (`tools.mcp.loop._signal_reconnect_and_wait`,
`tools.mcp.discovery.reconcile_mcp_servers_with_config`). Every call is guarded: on a Hermes build
where a name moved, the watchdog reports `unsupported` instead of failing. The image pins the Hermes
version it was tested with; see [Upgrading](Upgrading).
