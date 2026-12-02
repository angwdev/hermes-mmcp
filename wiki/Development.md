# Development

```
Dockerfile                         FROM nousresearch/hermes-agent:<version>@<digest> + the parts below
plugin/mmcp/                       the Hermes plugin (copied to /opt/hermes/plugins/mmcp)
  plugin.yaml                      manifest
  __init__.py                      register(ctx): tools, skills, CLI, watchdog
  watchdog.py                      reconnect state machine (pure, unit-tested) + thread driver
  bridge.py                        the only code that touches Hermes MCP internals (guarded)
  probe.py                         token-free TCP probe; minimal MCP streamable-HTTP client
  cli.py, tools.py, settings.py
  skills/*/SKILL.md
rootfs/etc/cont-init.d/03-mmcp-bootstrap   boot step (s6 cont-init, runs as the hermes user)
rootfs/opt/hermes-mmcp/            bootstrap.py, healthcheck.sh
tests/                             pytest, no Hermes or Docker needed
scripts/smoke.sh                   checks a running container
scripts/bump-hermes.sh             move the Hermes pin
```

## Loop

```sh
pytest -q tests
docker build -t hermes-mmcp:dev .
docker run -d --name hm-test -e MMCP_URL=http://<test-server>:8765/mcp -e API_SERVER_HOST=127.0.0.1 \
  -v "$PWD/testdata:/opt/data" hermes-mmcp:dev
printf '%s\n' "$TEST_TOKEN" | docker exec -i hm-test hermes mmcp connect --token-stdin
scripts/smoke.sh hm-test
```

Test the watchdog by restarting the test Minecraft server and watching
`docker exec hm-test cat /opt/data/mmcp/watchdog.json`.

To work on the plugin without rebuilding, mount it over the user plugin path:
`-v "$PWD/plugin/mmcp:/opt/data/plugins/mmcp:ro"` (a user copy overrides the bundled one).

## Releasing

1. Update `plugin/mmcp/plugin.yaml` `version`, `HERMES_MMCP_VERSION` default in the Dockerfile,
   `__version__` in `plugin/mmcp/__init__.py`, and CHANGELOG.md.
2. Tag `vX.Y.Z` and push the tag: CI tests, builds `linux/amd64` + `linux/arm64`, pushes to GHCR.
3. `gh release create vX.Y.Z --notes-from-tag` (or paste the CHANGELOG section).
