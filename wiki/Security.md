# Security

What Hermes may do in the world is set by the role of its MMCP token and MMCP's `security.max-effect`,
not by refusals in this image. MMCP's [Security and Roles](https://github.com/angwdev/mmcp/wiki/Security-and-Roles)
page covers tiers and roles; this page covers what the image adds.

## Who can reach what

MMCP reaches Hermes's API (port 8642) with `API_SERVER_KEY`. The example compose file publishes the port
on `127.0.0.1` only; MMCP uses the Docker network. Hermes reaches MMCP's `/mcp` with a bearer token whose
role caps every call. Players reach Hermes only through `/agent` (MMCP permission `mmcp.agent.order`),
as text inside MMCP's request.

## Player text is untrusted

An `/agent` message is written by a player and goes to the model. By default an API request may use
every Hermes toolset, including the terminal, files, web and browser, so a crafted message could try to
make the model read Hermes's own keys and tokens. Limit API requests to MMCP:

```
HERMES_API_TOOLSETS=mmcp,mmcp_kit,skills
```

This affects only the API server. Hermes's CLI and chat platforms keep their toolsets.

## The token

`hermes mmcp connect` reads the token from a hidden prompt or stdin, saves it only after MMCP accepted
it, and stores it in `data/.env`; config.yaml only holds `Bearer ${MMCP_TOKEN}`. Hermes does not tighten
file permissions inside a container, so keep `data/` readable only by the user that runs it.

The watchdog never sends the token when probing and never retries a rejected one, so it cannot get
Hermes's address locked out.

To rotate: create a new token in MMCP, run `hermes mmcp connect`, then `/mmcp revoke <id>` the old one.

## The plugin code

The plugin sits in `/opt/hermes/plugins/mmcp`, owned by root and not writable by Hermes, so an agent
session cannot change it.
