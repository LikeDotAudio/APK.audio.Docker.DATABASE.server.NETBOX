# 🗃️ DATABASE.server.NETBOX — the bench's inventory of record

[NetBox](https://github.com/netbox-community/netbox) (DCIM + IPAM) as a stack of its own:
**five upstream containers, no Dockerfile, no bind mount, one address on loopback**. It answers
*what is on the bench, and where* — sites, racks, devices, interfaces, cables, addresses, VLANs.
The wiki — principles, architecture, delivery, the manual — is in [Documentation/](Documentation/README.md).

| | |
|---|---|
| **Family** | DATABASE — what is stored |
| **Category** | Third-party server (DCIM/IPAM), run unmodified from upstream images |
| **Pipeline Stage** | 12 · Publish — the shell's Publication display files service reports here as journal entries; the NetBox display reads them back |
| **Web Portal Entry** | `http://127.0.0.1:8081/` (loopback only) — listed by DockTor from the `emit_endpoint Netbox-App … 8081` rows in `PODS/POD.manager/MANAGER.Docktor/K8/endpoints.sh` |
| **Compose project** | `netbox` (its own, not `apk-audio`) |
| **Pod** | `PODS/POD.database/` |

## What runs

| Container | Image | What it is |
|---|---|---|
| `Netbox-App` | `netboxcommunity/netbox:v4.7.0-5.1.0` | The web app (Granian, `8080` inside, published `127.0.0.1:8081`). The only container on two networks: `netbox` and `apk-audio_default` |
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
| `Documentation/🧩Manual and Artifacts/Netbox-DCIM-Container.md` | The manual: first boot, tokens, the Publication button, the security posture |
| `Documentation/🤝Standards and Protocols/SWITCH_PORTS_ROW.md` | The `ports` vs `ports-vendor` leaf ruling for switch agents |
| `Documentation/CONTRACTS.md` | What this stack does (and does not) put on the bus |

## Run

```sh
docker compose -f 'PODS/POD.database/DATABASE.server.NETBOX/Docker/docker-compose.yml' up -d
xdg-open http://127.0.0.1:8081/          # APKaudio / APKaudio1234!  (NETBOX_SUPERUSER_* override)
python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/netbox_probe.py'
```

DockTor brings it up with the rest of the bench (`NETBOX_COMPOSE_FILE` in
`PODS/POD.manager/MANAGER.Docktor/K8/_common.sh`). The stack needs two things that exist first: the
external volume `apk-audio-logs` and the network `apk-audio_default`.

First boot runs the migrations — the web healthcheck allows 90 s, and a `dependency failed to start:
container Netbox-App is unhealthy` on a cold volume usually means "still migrating"; run `up -d` again.

### The probe

`python3 SRC/netbox_probe.py [--netbox URL] [--token KEY] [--timeout S]` — exit codes:
`0` answered · `1` nothing answered · `2` answered and refused (or something else holds the port) ·
`3` no address known. The token defaults to `$NETBOX_API_TOKEN`.

Without `--netbox` the probe reads the address off the `emit_endpoint Netbox-App` row in
`PODS/POD.manager/MANAGER.Docktor/K8/endpoints.sh`, resolved from its own path. A `404` on `/login/` exits 2 and
names DockTor's `K8/free-ports.sh`: something else holds `127.0.0.1:8081`.

### Testing

There is no test suite here; nothing is built. The checks are `docker compose -f Docker/docker-compose.yml config -q`
(passes, 2026-10-30) and the probe against a running stack.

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
- **The loopback bind and the dev credentials are one decision.** `127.0.0.1:8081` is the only published
  port, `ALLOWED_HOSTS=*` and the public default secrets are only acceptable because of it; widening the
  bind means exporting `NETBOX_SUPERUSER_PASSWORD`, `NETBOX_SECRET_KEY`, `NETBOX_API_TOKEN_PEPPER`,
  `NETBOX_DB_PASSWORD`, `NETBOX_REDIS_PASSWORD` in the same act — compose `ports:` and SECURITY note.
- **A lifetime per policy.** Two Valkeys rather than one with two DB numbers: the queue persists, the
  cache does not — compose services `netbox-redis` and `netbox-redis-cache`.
- **No surprise traffic.** `RELEASE_CHECK_URL: ""` stops the release check phoning GitHub on a timer;
  `CORS_ORIGIN_WHITELIST` names the shell's origins (8080, 8455) instead of allowing all.
- **Read the address, never spell it** (refusal over fabrication): the probe has no default URL constant
  and returns exit 3 rather than guessing 8081 — `SRC/netbox_probe.py` `declared_base()` / `main()`.
- **Reachable-and-wrong is not down.** The probe separates "nothing answered" (1) from "answered and refused"
  (2), and treats zero rq workers as the failure it exists to catch — `SRC/netbox_probe.py`.
- **Writing into the inventory is a credentialed act.** Anonymous reads get 403 (image default
  `LOGIN_REQUIRED`); the shell's Publication button needs a separate write-enabled token kept in the
  browser — see the manual.

## Roadmap

No plans live here. Open work for this stack is on the ecosystem roadmap,
`Documentation/🛣Roadmap/roadmap.htm` in the APK.audio repository.

<!-- wiki:smoke -->
**Smoke test** — ❌ FAIL 5/6 since 2026-10-30 12:51 EDT — [results](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)
<!-- /wiki:smoke -->
