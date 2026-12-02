# Watchdog

## Why it exists

When the Minecraft server restarts, Hermes's MCP connection to MMCP dies. Stock Hermes retries while
MMCP is still down, then parks the server: MMCP's tools disappear from the agent, and Hermes probes
again only after 5 minutes, doubling the wait up to an hour if probes keep failing. A reconnect can also
come too early, because MMCP opens its port before every module has registered its tools.

In a test on our dev server (Paper 26.3, 23 modules), stock Hermes parked the link 19 seconds into the
restart and would have tried again only after 300 seconds. With the watchdog, the outage was seen after
14 seconds, MMCP's port came back after 55, the reconnect followed 20 seconds later (the grace period),
and all 137 tools were loaded 86 seconds after the restart began.

## How it works

The watchdog is a thread in the gateway process (`hermes gateway run`). After the gateway's own MCP
setup (three intervals, 30 seconds at most) it checks every `MMCP_WATCHDOG_INTERVAL` seconds (10).

Each check opens a TCP connection to MMCP's port, sends nothing, and waits 0.6 seconds. A live server
keeps the connection open; Docker's port proxy closes it at once when the container behind it is down.
No request means no token, so the probe never counts toward MMCP's lockout.

Then:

- If the port was down and has been up again for `MMCP_RECONNECT_GRACE` seconds (20), it forces a
  reconnect, even if Hermes still thinks it is connected to the old server process. If that fails, it
  tries again after another grace period.
- If the port is up but Hermes reports the server failed or missing, it reconnects with a backoff that
  starts at the check interval and doubles, up to 5 minutes. After `MMCP_RECONNECT_MAX_ATTEMPTS` (6)
  failures in a row it waits for the next outage or a `hermes mmcp reconnect`.
- After a successful reconnect it looks again once the grace period (at least 15 seconds) has passed.
  If fewer tools are loaded than the most it has seen, it reconnects again, at most twice, then accepts
  the new count (a module may have been removed).

It does not retry what a reconnect cannot fix: a rejected token (401, 403, Hermes's `needs_auth`), a
lockout (429), or a config error such as an unset `${MMCP_TOKEN}` or a URL that is not MCP.
`hermes mmcp status` then shows a `blocked` line until you fix it, usually with `hermes mmcp connect`.

## State and manual control

After every check the watchdog writes `data/mmcp/watchdog.json`, which `hermes mmcp status` reads.

`hermes mmcp reconnect` (and `connect`, after saving a token) leaves `data/mmcp/reconnect.request`. At
the next check the watchdog re-reads `mcp_servers.mmcp` and reconnects, even if it was blocked. If
MMCP's port is down at that moment, the request is dropped and the outage handling above takes over.
The agent's `mmcp_reconnect` tool reconnects directly, without re-reading the config.

## Turning it off

`MMCP_WATCHDOG=false` gives you stock behaviour: after a Minecraft restart, run
`docker compose restart hermes` or wait for Hermes's own probe.

## How it hooks into Hermes

Hermes has no plugin API for reviving a parked MCP server, so `plugin/mmcp/bridge.py` calls the same
internal functions as Hermes's own reload. If a newer Hermes moves them, the watchdog reports
`unsupported` instead of crashing. That is why the image pins Hermes (see [Upgrading](Upgrading)).
