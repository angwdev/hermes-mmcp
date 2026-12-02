# Development

```
Dockerfile                         FROM nousresearch/hermes-agent:<version>@<digest>, plus the parts below
plugin/mmcp/                       the Hermes plugin, copied to /opt/hermes/plugins/mmcp
  plugin.yaml                      manifest
  __init__.py                      register(ctx): tools, skills, CLI, watchdog
  watchdog.py                      reconnect logic (pure, unit-tested) and its thread
  bridge.py                        the only code that touches Hermes's MCP internals (guarded)
  probe.py                         token-free TCP probe, minimal streamable-HTTP MCP client
  cli.py, tools.py, settings.py
  skills/*/SKILL.md
rootfs/etc/cont-init.d/03-mmcp-bootstrap   boot step (s6 cont-init, runs as the hermes user)
rootfs/opt/hermes-mmcp/            bootstrap.py, healthcheck.sh
tests/                             pytest, needs neither Hermes nor Docker
scripts/smoke.sh                   read-only checks against a running container
scripts/api-test.py                one request through the API, the way MMCP sends it
scripts/bump-hermes.sh             moves the Hermes pin
scripts/publish-wiki.sh            pushes wiki/ to the GitHub wiki
```

## Working on it

```sh
pytest -q tests
docker build -t hermes-mmcp:dev .
docker run -d --name hm-test -e MMCP_URL=http://<test-server>:8765/mcp -e API_SERVER_HOST=127.0.0.1 \
  -v "$PWD/testdata:/opt/data" hermes-mmcp:dev
printf '%s\n' "$TEST_TOKEN" | docker exec -i hm-test hermes mmcp connect --token-stdin
scripts/smoke.sh hm-test
```

To test the watchdog, restart the test Minecraft server and watch
`docker exec hm-test cat /opt/data/mmcp/watchdog.json`.

`docker exec -i -u hermes hm-test /opt/hermes/.venv/bin/python - < scripts/api-test.py` sends one
request through the API that calls `server_status` and `mmcp_status` (one model call; 6 seconds in our
test).

To try plugin changes without a rebuild, mount the source over the user plugin path, which shadows the
bundled copy: `-v "$PWD/plugin/mmcp:/opt/data/plugins/mmcp:ro"`.

## Releasing

1. Bump the version in `plugin/mmcp/plugin.yaml`, the `HERMES_MMCP_VERSION` default in the Dockerfile,
   `__version__` in `plugin/mmcp/__init__.py` and `CLIENT` in `plugin/mmcp/probe.py`, and add a
   CHANGELOG.md section.
2. Tag `vX.Y.Z` and push the tag. CI tests, builds `linux/amd64` and `linux/arm64`, and pushes to GHCR.
3. `gh release create vX.Y.Z --notes-from-tag`, or paste the CHANGELOG section.
