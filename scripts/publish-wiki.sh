#!/usr/bin/env bash
# Push a repo's wiki/ folder to its GitHub wiki (<owner>/<repo>.wiki.git).
#   scripts/publish-wiki.sh [repo-dir] [owner/repo]
# GitHub creates the wiki git repo only after the first page exists: if the clone fails, open
# https://github.com/<owner>/<repo>/wiki once, save any page, and run this again.
set -euo pipefail
dir="$(cd "${1:-$(dirname "$0")/..}" && pwd)"
slug="${2:-$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null || true)}"
[ -n "$slug" ] || { echo "give owner/repo as the second argument" >&2; exit 2; }
[ -d "$dir/wiki" ] || { echo "$dir/wiki not found" >&2; exit 2; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
git clone -q "https://github.com/$slug.wiki.git" "$tmp/wiki"
rsync -a --delete --exclude .git "$dir/wiki/" "$tmp/wiki/"
cd "$tmp/wiki"
git add -A
if git diff --cached --quiet; then echo "wiki already up to date"; exit 0; fi
git -c user.name="$(git -C "$dir" config user.name)" -c user.email="$(git -C "$dir" config user.email)" \
    commit -q -m "Update wiki from $(git -C "$dir" rev-parse --short HEAD 2>/dev/null || echo working tree)"
git push -q origin HEAD
echo "published https://github.com/$slug/wiki"
