# 🗃️ DATABASE.server.NETBOX — the bench's inventory of record

**Documentation:** [Manual](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/MANUAL.md) · [Contracts](Documentation/%F0%9F%A4%9DStandards%20and%20Protocols/CONTRACTS.md) · [Character](Documentation/%F0%9F%8F%9BPhilosophy/CHARACTER.md) · [Ideas](Documentation/%F0%9F%92%A1Notes%20and%20Ideas/DEVELOPMENT-IDEAS.md)

[NetBox](https://github.com/netbox-community/netbox) (DCIM + IPAM) as a stack of its own:
**five upstream containers, no Dockerfile, no bind mount, one address on loopback**. It answers
*what is on the bench, and where* — sites, racks, devices, interfaces, cables, addresses, VLANs.
The wiki — principles, architecture, delivery, the manual — is in [Documentation/](Documentation/README.md).

| | |
|---|---|
| **Family** | DATABASE — what is stored |
| **Category** | Third-party server (DCIM/IPAM), run unmodified from upstream images |
| **Pipeline Stage** | 12 · Publish — the shell's Publication display files service reports here as journal entries; the NetBox display reads them back |
| **Web Portal Entry** | `http://127.0.0.1:8082/` (loopback only) — the port's one source is the `ports:` line in `Docker/docker-compose.yml`; DockTor lists it from the `audio.apk.endpoint.*` labels in that compose file; the root `check.sh netbox-port` holds the OS shell's fallback address to the same port |
| **Compose project** | `netbox` (its own, not `apk-audio`) |
| **Pod** | `PODS/POD.database/` |

## What runs

| Container | Image | What it is |
|---|---|---|
| `Netbox-App` | `netboxcommunity/netbox:v4.7.0-5.1.0` | The web app (Granian, `8080` inside, published `127.0.0.1:8082`). The only container on two networks: `netbox` and `apk-audio_default` |
| `Netbox-Worker` | same image, `manage.py rqworker` | Drains the job queue — webhooks, scripts, reports |
| `Netbox-Postgres` | `postgres:18-alpine` | **The inventory.** Nothing published; volume `netbox_postgres-data` |
| `Netbox-Valkey` | `valkey/valkey:9.1-alpine` | The job queue, `--appendonly yes`, persisted |
| `Netbox-Valkey-Cache` | `valkey/valkey:9.1-alpine` | The cache, deliberately not persisted |

## Files

| Path | What |
|---|---|
| `Docker/docker-compose.yml` | The whole stack. Every setting is a `${NETBOX_*:-default}` variable, each with its reason at its own line |
| `SRC/upstream.json` | The pin: image tags, digests, measured date, what was taken from and dropped from `netbox-docker` |
| `SRC/netbox_probe.py` | One HTTP question — is NetBox there, and (with a token) what version and how many rq workers |
| `SRC/api_contract.py` + `SRC/api_contract.json` | The API-compatibility check for every `upstream.json` bump: `/api/status/` and every list route PLUGIN.NETBOX reads, asserted against the fields it parses (token needed) |
| `SRC/tests/` | Unit tests for both against a stub NetBox (stdlib, no docker) |
| `Documentation/🧩Manual and Artifacts/Netbox-DCIM-Container.md` | The manual: first boot, tokens, the Publication button, the security posture |
| `Documentation/🤝Standards and Protocols/SWITCH_PORTS_ROW.md` | The `ports` vs `ports-vendor` leaf ruling for switch agents |
| `Documentation/CONTRACTS.md` | What this stack does (and does not) put on the bus |

## Run

```sh
docker compose -f 'PODS/POD.database/DATABASE.server.NETBOX/Docker/docker-compose.yml' up -d
xdg-open http://127.0.0.1:8082/          # APKaudio / APKaudio1234!  (NETBOX_SUPERUSER_* override)
python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/netbox_probe.py'
```

DockTor brings it up with the rest of the bench (`NETBOX_COMPOSE_FILE` in
`PODS/POD.manager/MANAGER.Docktor/K8/_common.sh`). The log volume `apk-audio-logs` is declared exactly as its owner
(DATABASE.volume.Log-STORAGE) declares it, so a clean-host `up` from the checkout root makes the right bind. The
network `apk-audio_default` stays `external: true` (it is apk-audio's) and must exist first; when it does not, the
probe's exit 1 says so.

First boot runs the migrations — the web healthcheck allows 90 s, and a `dependency failed to start:
container Netbox-App is unhealthy` on a cold volume usually means "still migrating"; run `up -d` again.

### The probe

`python3 SRC/netbox_probe.py [--netbox URL] [--token KEY] [--timeout S]` — exit codes:
`0` answered · `1` nothing answered · `2` answered and refused (or something else holds the port) ·
`3` no address known. The token defaults to `$NETBOX_API_TOKEN`.

Without `--netbox` the probe asks `$NETBOX_URL`, else reads the `127.0.0.1:<port>:8080` line of this stack's own
`Docker/docker-compose.yml` — never another repository's files, so a copy of this stack outside the monorepo still
knows its address. A `404` on `/login/` exits 2 and names DockTor's `K8/free-ports.sh`: something else holds
`127.0.0.1:8082`.

### The API contract (on every bump)

`NETBOX_API_TOKEN=… python3 SRC/api_contract.py [--netbox URL]` asks `/api/status/` and, with `?limit=1`, every
list route in `SRC/api_contract.json` — the ones PLUGIN.NETBOX's `api.rs`, `dcim.rs` and `sync.rs` read — and
asserts the fields that crate parses and the NetBox major version. Same exit codes as the probe. It is the last step
of `bumping` in `SRC/upstream.json`; add a route or field to the JSON the day the plugin starts reading it.

### Testing

```sh
python3 -m unittest discover -s 'PODS/POD.database/DATABASE.server.NETBOX/SRC/tests' -v
```

19 tests against a stub NetBox (stdlib `http.server`, no docker): the probe's exit codes 0/1/2/3, the address rule
(`--netbox` > `$NETBOX_URL` > the compose line, and no read of another repository), the missing-network hint, and
`api_contract.py` passing, failing on a missing field or a major bump, and its 1/2 codes. Nothing is built; also
`docker compose -f Docker/docker-compose.yml config -q`, and the probe against the running stack.

## Philosophy

What this stack actually does, and where:

- **The recipe is upstream's; only the decisions are ours.** Five services in the netbox-docker 5.1.0
  arrangement, pinned by tag and digest, with every local difference commented at its own line —
  `SRC/upstream.json` (`the_recipe_is_not_ours`), `Docker/docker-compose.yml` header.
- **Third-party software gets its own compose project** (Dockers law 4): `name: netbox`, because
  `--remove-orphans` under a shared project could take the Postgres volume that *is* the inventory —
  `Docker/docker-compose.yml`.
- **State lives in volumes pinned by `name:`** (Dockers law 7): all five volumes spell their names out so
  a project rename cannot re-point the inventory at an empty volume — `volumes:` block of the compose file.
- **The loopback bind and the dev credentials are one decision.** `127.0.0.1:8082` is the only published
  port, `ALLOWED_HOSTS=*` and the public default secrets are only acceptable because of it; widening the
  bind means exporting `NETBOX_SUPERUSER_PASSWORD`, `NETBOX_SECRET_KEY`, `NETBOX_API_TOKEN_PEPPER`,
  `NETBOX_DB_PASSWORD`, `NETBOX_REDIS_PASSWORD` in the same act — compose `ports:` and SECURITY note.
- **A lifetime per policy.** Two Valkeys rather than one with two DB numbers: the queue persists, the
  cache does not — compose services `netbox-redis` and `netbox-redis-cache`.
- **No surprise traffic.** `RELEASE_CHECK_URL: ""` stops the release check phoning GitHub on a timer;
  `CORS_ORIGIN_WHITELIST` names the shell's origins (8080, 8455) instead of allowing all.
- **Read the address, never spell it** (refusal over fabrication): the probe has no default URL constant;
  it reads this stack's own compose `ports:` line and returns exit 3 rather than guessing —
  `SRC/netbox_probe.py` `declared_base()` / `resolve_base()`.
- **Reachable-and-wrong is not down.** The probe separates "nothing answered" (1) from "answered and refused"
  (2), and treats zero rq workers as the failure it exists to catch — `SRC/netbox_probe.py`.
- **Writing into the inventory is a credentialed act.** Anonymous reads get 403 (image default
  `LOGIN_REQUIRED`); the shell's Publication button needs a separate write-enabled token kept in the
  browser — see the manual.

## Roadmap

No plans live here. Open work for this stack is on the ecosystem roadmap,
`Documentation/🛣Roadmap/roadmap.htm` in the APK.audio repository.

<!-- wiki:smoke -->
**Smoke test** — ✅ PASS 6/6 since 2026-10-30 14:35 EDT — [results](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)
<!-- /wiki:smoke -->
