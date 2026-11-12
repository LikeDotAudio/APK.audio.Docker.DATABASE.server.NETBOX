# Delivery — DATABASE.server.NETBOX

| | |
|---|---|
| **Built by** | nothing — five upstream images pulled by tag (`netboxcommunity/netbox:v4.7.0-5.1.0`, `postgres:18-alpine`, `valkey/valkey:9.1-alpine` ×2). Digests in `SRC/upstream.json`. |
| **Tested by** | `python3 -m unittest discover -s SRC/tests` (16 tests, stub NetBox); `docker compose -f Docker/docker-compose.yml config -q`; `SRC/netbox_probe.py` against the running stack, and `SRC/api_contract.py` (with a token) on every bump. The monorepo's `.apk.scripts/smoke.py` records container state in [SMOKE.md](../🧩Manual%20and%20Artifacts/SMOKE.md). |
| **Started by** | DockTor (`NETBOX_COMPOSE_FILE`, `for_each_stack` in `K8/_common.sh`) or the compose command by hand. |
| **Lands at** | project `netbox`; `http://127.0.0.1:8082/` on the bench host only; data in the `netbox_postgres-data` volume (the one irreplaceable thing here). |
| **Source** | https://github.com/LikeDotAudio/APK.audio.Docker.DATABASE.server.NETBOX.git, submodule of APK.audio at `PODS/POD.database/`; pushed by the root's `.apk.scripts/deploy_all.py`. |

## Not automated

- No CI, no image of ours, no public URL.
- Bumping a version: edit the tag, pull, re-measure the digest into `SRC/upstream.json` by hand. A Postgres major bump
  is a `pg_upgrade`, not a tag edit.
- API tokens (read for the bench tools, write for Publication) are minted by hand in the UI.
- Backups of `netbox_postgres-data` are not scheduled anywhere here.
- The port's consumers (`endpoints.sh`, PLUGIN.NETBOX, WEB.OsApi) are held to the compose line by the root `check.sh netbox-port`, run by hand.
- `SRC/api_contract.py` needs a minted token, so it is run by hand on a bump, not on a schedule.

## Delivered 2026-11-04

From this repository's own commits (the commit message is the record):

- docs(netbox): how the shell window finds the stack and what it shows before a token (`235092d`)

## Delivered 2026-10-31: portable file names (no `:` `|` or case twins)

- The monorepo now checks out on Windows and macOS: no tracked name holds `<>:"|?*`, a trailing dot or space, a device name or a case-only twin. Colon folders became dot folders (the POD.x convention).
- References to the renamed folders updated (`APK.audio.mount.sh`). Docs/comments only, no behaviour change.

## Delivered from the 2026-10-30 audit

The stack is the bench's inventory of record in POD.database; PLUGIN.NETBOX is its bus face and the OS shell's Publication display its browser client.

- **The probe no longer reads DockTor's tree** — `SRC/netbox_probe.py` resolves `--netbox`, then `$NETBOX_URL`, then this stack's own compose `ports:` line (`resolve_base()` / `declared_base()`); the `endpoints.sh` path walk is gone. Verified: unit tests (address precedence, no `MANAGER.Docktor` in the source) and a live run against `Netbox-App` → `GET http://127.0.0.1:8082/login/` 200, exit 0.
- **The port is one published fact** — the compose `"127.0.0.1:8082:8080"` line is the source (comment rewritten to say so, kept literal because it is read); the probe and `api_contract.py` read it, and the remaining copies are consumers. Handoffs filed for DockTor `K8/endpoints.sh`, PLUGIN.NETBOX and WEB.OsApi to read it (or `$NETBOX_URL`) instead of restating it; until they do, the root `check.sh netbox-port` keeps them in step.
- **API-compatibility check for bumps** — `SRC/api_contract.json` records what PLUGIN.NETBOX parses (`/api/status/` fields, `{count, results}` and row fields of nine list routes, NetBox major 4); `SRC/api_contract.py` asks each with `?limit=1` and asserts them; `upstream.json` `bumping` ends with it. Verified: unit tests (pass, missing field, major bump, refused/no token, unreachable). Not run live: it needs an API token, and minting one writes to the inventory (owner's step on the next bump).
- **One environment block for app and worker** — `x-netbox-env: &netbox-env` holds the DB/REDIS/SECRET/RELEASE_CHECK lines once; both services merge it. Verified: `docker compose config --format json` before and after are identical for all five services.
- **Log volume declared like its owner** — `apk-audio-logs` is no longer `external:`; it carries the owner's exact bind declaration (as the POD.THICK plugins do), so a clean-host `up` works. The network stays external (it is apk-audio's) and the probe now says when it is missing (`network_hint()`). Verified: resolved config matches the live volume's options (`device …/Documentation/LOGS`, `o: bind`, `type: none`); unit test for the hint.
- **Unit tests for the probe's exit codes** — `SRC/tests/test_netbox_probe.py`: 0 (no token / with token), 1 (closed port, missing network), 2 (not the login page, token refused), 3 (no address). Verified: `python3 -m unittest discover -s SRC/tests` → 16 tests OK.
- **Self-described endpoints (round 2, for DockTor #4)** — `Netbox-App` carries `audio.apk.purpose` + three `audio.apk.endpoint.<n>` labels (UI, REST API, GraphQL on `localhost:8082`) in `Docker/docker-compose.yml`, so DockTor's `K8/endpoints.sh` can drop its three hand-kept Netbox-App rows once the container is recreated (owner's next `up`). A unit test holds the labels to the `ports:` line. Verified: `docker compose config -q`; `python3 -m unittest discover -s SRC/tests` → 17 OK.
- **API contract covers every field PLUGIN.NETBOX reads (final round, P03 handoff)** — `SRC/api_contract.json` adds the fields `dcim.rs` `TABLES` reads with a null fallback as `optional` (status `netbox-full-version`, `hostname`; sites `status`, `device_count`, `rack_count`; racks `site`, `status`, `device_count`; devices `status`, `site`, `rack`, `position`, `role`, `device_type`, `primary_ip`; ip-addresses `status`, `dns_name`, `assigned_object`): an absent one warns, a missing required one fails. The port comment now records that PLUGIN.NETBOX (a2d25ee) and WEB.OsApi (accd14c) read `$NETBOX_URL`. Verified: `python3 -m unittest discover -s SRC/tests` → 19 OK.

## Releases
- **Released `2.0.0`, tag `v2.0.0`** (2026-11-01, ROAD-3452, the owner's V2) — no SDK pin; every manifest says 2.0.0; GitHub release `v2.0.0`.
