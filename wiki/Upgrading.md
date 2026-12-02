# Upgrading

## Image tags

| Tag | Meaning |
|---|---|
| `X.Y.Z` | A release of this image. |
| `X.Y.Z-hermesvA.B.C` | The same, naming the Hermes Agent version inside. |
| `X.Y` | Latest patch of a minor release. |
| `latest` | Latest release. |
| `edge` | Latest build of `main`. |
| `sha-<commit>` | One exact build. |

Pin `X.Y.Z` on a server you care about. To upgrade, change the tag and run:

```sh
docker compose pull && docker compose up -d
docker exec hermes hermes mmcp status --auth
```

Config, keys, sessions and memories stay in `data/`. The boot step re-applies your MMCP settings, as on
every start.

## The Hermes version inside

Each release pins one Hermes Agent version by digest. New Hermes versions come with new images, so pull
a newer image instead of running `hermes update` in the container.

Before a release the maintainer moves the pin with `scripts/bump-hermes.sh` and runs the tests and
`scripts/smoke.sh`, because the watchdog uses Hermes internals that can change. If they do, it reports
`unsupported` instead of failing, and the rest of the plugin keeps working.

## Rolling back

Put the previous tag back and run `docker compose up -d`. To return to stock Hermes, use
`nousresearch/hermes-agent:<version>`. The MMCP connection is plain Hermes config and keeps working; you
lose the watchdog, `hermes mmcp` and the extra tools and skills.
