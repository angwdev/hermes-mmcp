#!/bin/sh
# Docker HEALTHCHECK: the API server answers /health when it is enabled; otherwise the gateway
# process must be running.
if [ "${API_SERVER_ENABLED:-false}" = "true" ]; then
    exec curl -fsS -m 5 "http://127.0.0.1:${API_SERVER_PORT:-8642}/health" >/dev/null
fi
pgrep -f "hermes_cli.main" >/dev/null
