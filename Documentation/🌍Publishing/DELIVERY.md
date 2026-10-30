# Delivery — DATABASE.server.NETBOX

| | |
|---|---|
| **Built by** | nothing — five upstream images pulled by tag (`netboxcommunity/netbox:v4.7.0-5.1.0`, `postgres:18-alpine`, `valkey/valkey:9.1-alpine` ×2). Digests in `SRC/upstream.json`. |
| **Tested by** | `docker compose -f Docker/docker-compose.yml config -q`, and `SRC/netbox_probe.py` against the running stack. No test suite. The monorepo's `.apk.scripts/smoke.py` records container state in [SMOKE.md](../🧩Manual%20and%20Artifacts/SMOKE.md). |
| **Started by** | DockTor (`NETBOX_COMPOSE_FILE`, `for_each_stack` in `K8/_common.sh`) or the compose command by hand. |
| **Lands at** | project `netbox`; `http://127.0.0.1:8081/` on the bench host only; data in the `netbox_postgres-data` volume (the one irreplaceable thing here). |
| **Source** | https://github.com/LikeDotAudio/APK.audio.Docker.DATABASE.server.NETBOX.git, submodule of APK.audio at `PODS/POD.database/`; pushed by the root's `.apk.scripts/deploy_all.py`. |

## Not automated

- No CI, no image of ours, no public URL.
- Bumping a version: edit the tag, pull, re-measure the digest into `SRC/upstream.json` by hand. A Postgres major bump
  is a `pg_upgrade`, not a tag edit.
- API tokens (read for the bench tools, write for Publication) are minted by hand in the UI.
- Backups of `netbox_postgres-data` are not scheduled anywhere here.
- Nothing checks the port agrees across compose, `endpoints.sh` and PLUGIN.NETBOX's `DEFAULT_BASE`.
