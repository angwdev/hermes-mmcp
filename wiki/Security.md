# Security

MMCP's model is "as open as the operator configures": what Hermes may do in the world is decided by
the role of the token you give it, not by refusals in code. This page covers what the image adds.

## Who can reach what

| Path | Protection |
|---|---|
| MMCP → Hermes API (`:8642`) | `API_SERVER_KEY`. The example compose publishes the port on `127.0.0.1` only; MMCP reaches it over the Docker network. |
| Hermes → MMCP (`/mcp`) | MMCP bearer token with a role. The role's tier caps every call. |
| Players → Hermes | Only through `/agent` (MMCP permission `mmcp.agent.order`), as text inside MMCP's request. |

## Player text is untrusted

An `/agent` message is written by a player and reaches the model. By default Hermes API requests can
use every Hermes toolset, including `terminal`, file tools, web and browser, so a crafted message could
try to make the model read Hermes's own files (keys, tokens). Restrict API requests to MMCP:

```
HERMES_API_TOOLSETS=mmcp,mmcp_kit
```

Admins who use the same Hermes for other work (CLI, chat platforms) keep their full toolsets there;
the setting affects only the API server.

## The token

- `hermes mmcp connect` saves the token only after MMCP accepted it, reads it from a hidden prompt or
  stdin, and stores it in `data/.env` (mode 600). config.yaml holds only `Bearer ${MMCP_TOKEN}`.
- The watchdog never sends the token while probing, and never retries a rejected token, so it cannot
  lock the Hermes address out of MMCP.
- Rotate: make a new token in MMCP, `hermes mmcp connect`, then revoke the old one in MMCP.

## The plugin code

The plugin is installed in `/opt/hermes/plugins/mmcp`, which is root-owned and read-only at runtime, so
an agent session cannot modify it.
