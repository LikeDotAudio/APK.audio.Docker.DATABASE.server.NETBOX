# Contracts: DATABASE.server.NETBOX

This stack has no bus binding: no container and no script here connects to the MQTT broker. The bus side of NetBox is `PLUGIN.NETBOX`, a separate repository.

## Ports and networks

| Contract | Kept at |
|---|---|
| HTTP `127.0.0.1:8082` to container port 8080, the only published port | `Docker/docker-compose.yml:180` |
| Compose project `netbox`, network `netbox` | `Docker/docker-compose.yml:31`, `:364` |
| External network `apk-audio_default`, joined by `Netbox-App` only | `Docker/docker-compose.yml:370-371` |
| Self-description labels `audio.apk.purpose`, `audio.apk.endpoint.1..3` | `Docker/docker-compose.yml:87-90` |

## HTTP (upstream NetBox)

- `GET /login/` is the only anonymous page. The health check and the probe use it.
- `/api/` and `/graphql/` need a token in `Authorization: Token <key>` (`SRC/netbox_probe.py:103`).
- CORS allows only the shell origins on ports 8080 and 8455 (`Docker/docker-compose.yml:157`).

## The fields PLUGIN.NETBOX reads (`SRC/api_contract.json`)

`GET /api/status/` needs `netbox-version`, `django-version`, `python-version` (strings), `rq-workers-running` (integer) and `plugins` (object). NetBox major version 4.

Each list answers `{count, results}`. Required row fields:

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

## Related page

[SWITCH_PORTS_ROW.md](SWITCH_PORTS_ROW.md) is a ruling about the `ports` bus leaf of switch agents. The stack itself does not publish it.
