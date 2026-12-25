# Contracts: DATABASE.server.NETBOX

This stack has no bus binding: no container and no script here connects to the MQTT broker. The bus side of NetBox is `PLUGIN.NETBOX`, a separate repository.

## Ports and networks

| Contract | Kept at |
|---|---|
| HTTP `127.0.0.1:8082` to container port 8080, the only published port | `Docker/docker-compose.yml:180` |
| Compose project `netbox`, network `netbox` | `Docker/docker-compose.yml:31`, `:363-364` |
| External network `apk-audio_default`, joined by `Netbox-App` only | `Docker/docker-compose.yml:370-371` |
| Self-description labels `audio.apk.purpose`, `audio.apk.endpoint.1..3` | `Docker/docker-compose.yml:87-90` |

## HTTP (upstream NetBox)

- `GET /login/` is the only anonymous page. The health check and the probe use it.
- `/api/` and `/graphql/` need a token in `Authorization: Token <key>` (`SRC/netbox_probe.py:103`).
- CORS allows only the shell origins on ports 8080 and 8455 (`Docker/docker-compose.yml:157`).

## The fields PLUGIN.NETBOX reads (`SRC/api_contract.json`)

`GET /api/status/` needs `netbox-version`, `django-version`, `python-version` (strings), `rq-workers-running` (integer) and `plugins` (object). NetBox major version 4.

`netbox-full-version` and `hostname` are optional status fields (`SRC/api_contract.json:13-16`). Each list answers `{count, results}`. The check asks each route with `?limit=1` (`SRC/api_contract.py:76`). Required row fields:

| Route | Required | Optional (null fallback) |
|---|---|---|
| `dcim/sites/` | id, name, slug | status, device_count, rack_count |
| `dcim/racks/` | id, name, u_height | site, status, device_count |
| `dcim/manufacturers/`, `dcim/device-roles/`, `dcim/interfaces/` | id, name | |
| `dcim/device-types/` | id, model | |
| `dcim/devices/` | id, name, serial, asset_tag | status, site, rack, position, role, device_type, primary_ip |
| `dcim/cables/` | id | |
| `ipam/ip-addresses/` | id, address, family | status, dns_name, assigned_object |

## Command line

| Command | Arguments | Exit status |
|---|---|---|
| `SRC/netbox_probe.py` (`:128`) | `--netbox`, `--token`, `--timeout` | 0 answered, 1 nothing, 2 refused or wrong, 3 no address |
| `SRC/api_contract.py` (`:98`) | `--netbox`, `--token`, `--contract`, `--timeout` | the same codes |

Address order: `--netbox`, then `NETBOX_URL`, then the `127.0.0.1:<port>:8080` line of this compose file (`SRC/netbox_probe.py:52`, `:76`). Token default: `NETBOX_API_TOKEN`.

## Environment variables (compose)

Every setting is `${NETBOX_*:-default}` in `Docker/docker-compose.yml`. The main ones are:

- Versions: `NETBOX_VERSION` (`v4.7.0-5.1.0`), `NETBOX_POSTGRES_VERSION`, `NETBOX_VALKEY_VERSION`.
- Secrets (development defaults, change before any wider use): `NETBOX_DB_PASSWORD`, `NETBOX_REDIS_PASSWORD`, `NETBOX_SECRET_KEY`, `NETBOX_API_TOKEN_PEPPER`, `NETBOX_SUPERUSER_PASSWORD`.
- Behaviour: `NETBOX_ALLOWED_HOSTS`, `NETBOX_CORS_ORIGINS`, `NETBOX_METRICS_ENABLED`, `NETBOX_WORKERS`, `NETBOX_SKIP_SUPERUSER`.

## State and logs

Named volumes `netbox_media-files`, `netbox_reports-files`, `netbox_scripts-files`, `netbox_postgres-data`, `netbox_valkey-data` (`:332-342`). Logs go to `/logs/<container>` on `apk-audio-logs`.

## Containers, images and health checks

| Container (service) | Image | Health check | Kept at |
|---|---|---|---|
| `Netbox-App` (`netbox`) | `netboxcommunity/netbox:${NETBOX_VERSION}` | `curl http://localhost:8080/login/` | `Docker/docker-compose.yml:76-207` |
| `Netbox-Worker` (`netbox-worker`), command `manage.py rqworker` | same | process `rqworker` exists | `:210-240` |
| `Netbox-Postgres` (`netbox-postgres`) | `postgres:${NETBOX_POSTGRES_VERSION}` | `pg_isready` | `:245-271` |
| `Netbox-Valkey` (`netbox-redis`), `--appendonly yes`, database 0 | `valkey/valkey:${NETBOX_VALKEY_VERSION}` | `PING` answers `PONG` | `:274-302` |
| `Netbox-Valkey-Cache` (`netbox-redis-cache`), not persisted, database 1 | same | `PING` answers `PONG` | `:305-326` |

Volume mounts: `/opt/netbox/netbox/{media,reports,scripts}` (`:181-190`), `/var/lib/postgresql` (`:261`), `/data` (`:292`). The `apk-audio-logs` volume is a bind of `${APKAUDIO_REPO:-$PWD}/Documentation/LOGS` (`:352-358`).

## Other compose variables

- `NETBOX_DB_NAME`, `NETBOX_DB_USER` (default `netbox`, `:42-43`), `NETBOX_SUPERUSER_NAME`, `NETBOX_SUPERUSER_EMAIL` (`:129-130`).
- `APKAUDIO_REPO` (`:358`). Each container gets `APKAUDIO_LOG_DIR=/logs/<container>` (`:163`, `:227`, `:253`, `:288`, `:315`).
- Fixed values: `RELEASE_CHECK_URL` empty (`:71`), `GRAPHQL_ENABLED` and `WEBHOOKS_ENABLED` `"true"` (`:158-159`), `GRANIAN_WORKERS` from `NETBOX_WORKERS` (default 4, `:161`).

## Probe behaviour

- The probe reads the published port with the pattern `"<ip>:<port>:8080"`; `0.0.0.0` becomes `127.0.0.1` (`SRC/netbox_probe.py:67-73`). Each response body read stops at 200 000 bytes (`:123-125`). The default timeout is 5 s (`:135`).
- After no answer the probe runs `docker network inspect apk-audio_default` to add a hint (`:83-100`).
- The API check treats 401 or 403 on any route as a refused token, exit 2 (`SRC/api_contract.py:46-47`, `:123-125`).

## File formats

- `SRC/api_contract.json`: `netbox_major`, `status {path, fields{name: str|int|dict|list}, optional[]}`, `lists {route: {required[], optional[]}}`; the key `_` is a comment (`SRC/api_contract.py:30`, `:56-94`).
- `SRC/upstream.json`: the image pin record with `images.<name>.{tag, digest, reads}`, `measured` and `bumping[]`. No script reads it.

## Related page

[SWITCH_PORTS_ROW.md](SWITCH_PORTS_ROW.md) is a ruling about the `ports` bus leaf of switch agents. The stack itself does not publish it.

## Audit coverage

Line-by-line audit, 2026-12-24.

Files read: `Docker/docker-compose.yml`, `SRC/netbox_probe.py`, `SRC/api_contract.py`, `SRC/api_contract.json`, `SRC/upstream.json`, `SRC/tests/test_netbox_probe.py`, `README.md`, `.gitignore`.

First-party files not read: none. Pages under `Documentation/` other than this one, and `LICENSE`, are not part of this audit.
