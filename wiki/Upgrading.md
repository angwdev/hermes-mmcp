# Upgrading

## Image tags

| Tag | Meaning |
|---|---|
| `X.Y.Z` | A release of this image (plugin version). |
| `X.Y.Z-hermesvA.B.C` | The same, naming the Hermes Agent version inside. |
| `X.Y` | Latest patch of a minor release. |
| `latest` | Latest release. |
| `edge` | Latest build of `main`. |
| `sha-<commit>` | One exact build. |

Pin `X.Y.Z` in production. Upgrade:

```sh
docker compose pull && docker compose up -d
docker exec hermes hermes mmcp status --auth
```

Your `data/` (config, keys, sessions, memories) is never touched by an image upgrade, other than the
boot step's MMCP settings.

## Hermes inside

Each image release pins one Hermes Agent version by digest. `hermes update` inside the container does
not apply (the install tree is read-only); new Hermes versions arrive with a new hermes-mmcp image.
Maintainers move the pin with `scripts/bump-hermes.sh`, then run the tests and a smoke test before
releasing: the watchdog uses Hermes internals that can move between versions (it degrades to
"unsupported" rather than failing, and the rest of the plugin keeps working).

## Rolling back

Set the previous tag in `docker-compose.yml` and `docker compose up -d`. To return to stock Hermes,
use `nousresearch/hermes-agent:<version>`: the MMCP connection keeps working (it is plain Hermes
config); you lose the watchdog, the `hermes mmcp` command and the extra tools/skills.
