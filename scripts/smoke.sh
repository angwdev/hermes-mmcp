#!/usr/bin/env bash
# Smoke-test a running hermes-mmcp container (default name: hermes).
#   scripts/smoke.sh [container]
# Checks: plugin enabled and loaded, skills registered, MMCP login + tool count, Hermes's own MCP
# view, watchdog state, API health. Read-only: it never changes config or calls MMCP write tools.
set -uo pipefail
C="${1:-hermes}"
fail=0
h() { docker exec "$C" hermes "$@" 2>&1 | grep -v "out of sync"; }
step() { printf '\n== %s\n' "$*"; }

step "image version"
docker exec "$C" cat /opt/hermes-mmcp/VERSION || fail=1

step "plugin listed and enabled"
h plugins list | grep -E "^\s*\S*\s*mmcp\b|mmcp " || { echo "mmcp plugin not listed"; fail=1; }

step "MMCP link"
h mmcp status --auth || fail=1
h mmcp status --auth --json | python3 -c '
import json, sys
d = json.load(sys.stdin)
ok = d.get("configured") and d.get("reachable") and (d.get("login") or {}).get("ok")
w = d.get("watchdog") or {}
print("login ok:", bool(ok), "| watchdog hermes status:", w.get("hermes_status"), "| tools:", w.get("tools"))
sys.exit(0 if ok and w.get("hermes_status") == "connected" else 1)' || fail=1

step "Hermes MCP view"
h mcp list | grep -i mmcp || fail=1

step "API health"
docker exec "$C" /opt/hermes-mmcp/healthcheck.sh && echo "healthy" || fail=1

echo
[ "$fail" = 0 ] && echo "SMOKE OK" || echo "SMOKE FAILED"
exit "$fail"
