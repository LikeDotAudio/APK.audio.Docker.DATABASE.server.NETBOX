# Architecture — DATABASE.server.NETBOX

NetBox 4.7 (DCIM + IPAM) run unmodified from upstream images. The user's manual — first boot, tokens, the
Publication button, security — is [Netbox-DCIM-Container.md](Netbox-DCIM-Container.md); this page is the shape.

## Use

```sh
docker compose -f 'PODS/POD.database/DATABASE.server.NETBOX/Docker/docker-compose.yml' up -d
xdg-open http://127.0.0.1:8082/          # APKaudio / APKaudio1234!
python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/netbox_probe.py' [--netbox URL] [--token KEY]
```

Needs first: the network `apk-audio_default` (external). The log volume `apk-audio-logs` is declared identical to
its owner's bind, so a clean-host `up` creates it correctly. DockTor starts it with the bench
(`NETBOX_COMPOSE_FILE` via `stack_compose_file_into` in `PODS/POD.manager/MANAGER.Docktor/K8/_common.sh`).

## Containers (project `netbox`, network `netbox`)

```
                   127.0.0.1:8082
                         │
                  ┌──────▼──────┐   apk-audio_default   Plugin-NETBOX / Plugin-NETBOX-Sync
                  │ Netbox-App  │◀──────────────────── http://Netbox-App:8080
                  │ granian:8080│
                  └──┬───┬───┬──┘
         ┌───────────┘   │   └────────────┐
 Netbox-Postgres   Netbox-Valkey   Netbox-Valkey-Cache
 (the inventory)   (queue, AOF)    (cache, volatile)
                         ▲
                  Netbox-Worker  (same image, manage.py rqworker)
```

- `Netbox-App` waits on all three stores being healthy; its healthcheck is `GET /login/` with a 90 s start period
  (first boot migrates).
- `Netbox-Worker` waits on `Netbox-App` being healthy and runs with `SKIP_SUPERUSER=true`.
- Only `Netbox-App` joins `apk-audio_default`; Postgres and Valkey resolve only on `netbox`.
- Every container writes logs under `/logs/<name>` on `apk-audio-logs`.

## Files

| File | Role |
|---|---|
| `Docker/docker-compose.yml` | the whole stack; every setting a `${NETBOX_*:-default}` |
| `SRC/upstream.json` | pin: tags, digests, measured date, what was taken from / dropped from netbox-docker |
| `SRC/netbox_probe.py` | `GET /login/`, then (with a token) `GET /api/status/`; exit 0 answered, 1 nothing, 2 refused or wrong service, 3 no address |
| `SRC/api_contract.py`, `SRC/api_contract.json` | on a bump: `/api/status/` + every list route PLUGIN.NETBOX reads (`?limit=1`), fields asserted; same exit codes |
| `SRC/tests/test_netbox_probe.py` | unit tests for both against a stub NetBox |
| `Documentation/🤝Standards and Protocols/CONTRACTS.md` | ports, HTTP fields, command line and environment |
| `Documentation/🤝Standards and Protocols/SWITCH_PORTS_ROW.md` | the `ports` vs `ports-vendor` leaf ruling |

## The probe's address

`resolve_base()`: `--netbox`, else `$NETBOX_URL`, else `declared_base()`, which reads the `"127.0.0.1:<port>:8080"`
line of this stack's own `Docker/docker-compose.yml` (path derived from the probe's own location). That line is the
port's one source; the probe reads no other repository, and never runs compose, so it answers on a bench where docker
is down. When nothing answers it also asks `docker network inspect apk-audio_default` and says if the network is
missing (`network_hint()`).

## Who talks to it

- **PLUGIN.NETBOX** (`apkaudio-netbox`): `netbox-agent` publishes retained status leaves, `netbox-sync` writes DCIM
  records — both over `http://Netbox-App:8080`.
- **The OS shell** (browser): Publication's `🗄️ NetBox` button and the NetBox display, through CORS from
  `:8080` / `:8455` with an `Authorization: Token` header.
- **DockTor** `K8/api.sh`, `K8/apps.sh` with `NETBOX_API_TOKEN`.
