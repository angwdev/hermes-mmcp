#!/usr/bin/env bash
# Point the Dockerfile at a newer official Hermes Agent image: version tag + multi-arch digest.
#   scripts/bump-hermes.sh            -> the current "stable" tag's version
#   scripts/bump-hermes.sh v0.24.0    -> that version
# Then: rebuild, run scripts/smoke.sh against a test container, update CHANGELOG.md.
set -euo pipefail
cd "$(dirname "$0")/.."
want="${1:-}"
api="https://hub.docker.com/v2/repositories/nousresearch/hermes-agent/tags"
if [ -z "$want" ]; then
    digest=$(curl -fsS "$api/stable" | python3 -c 'import json,sys; print(json.load(sys.stdin)["digest"])')
    want=$(curl -fsS "$api?page_size=50&ordering=last_updated" | python3 -c '
import json, re, sys
d = sys.argv[1]
for t in json.load(sys.stdin)["results"]:
    if t.get("digest") == d and re.fullmatch(r"v\d+\.\d+\.\d+", t["name"]):
        print(t["name"]); break' "$digest")
fi
[ -n "$want" ] || { echo "could not find a version tag for stable" >&2; exit 1; }
digest=$(curl -fsS "$api/$want" | python3 -c 'import json,sys; print(json.load(sys.stdin)["digest"])')
sed -i -E "s/^ARG HERMES_VERSION=.*/ARG HERMES_VERSION=$want/; s/^ARG HERMES_DIGEST=.*/ARG HERMES_DIGEST=$digest/" Dockerfile
echo "Dockerfile -> nousresearch/hermes-agent:$want@$digest"
