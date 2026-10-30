# Architecture — DATABASE.server.NETBOX

NetBox 4.7 (DCIM + IPAM) run unmodified from upstream images. The user's manual — first boot, tokens, the
Publication button, security — is [Netbox-DCIM-Container.md](Netbox-DCIM-Container.md); this page is the shape.

## Use

```sh
docker compose -f 'PODS/POD.database/DATABASE.server.NETBOX/Docker/docker-compose.yml' up -d
xdg-open http://127.0.0.1:8081/          # APKaudio / APKaudio1234!
python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/netbox_probe.py' [--netbox URL] [--token KEY]
```

Needs first: external volume `apk-audio-logs` and network `apk-audio_default`. DockTor starts it with the bench
(`NETBOX_COMPOSE_FILE` via `stack_compose_file_into` in `PODS/POD.manager/MANAGER.Docktor/K8/_common.sh`).

## Containers (project `netbox`, network `netbox`)

```
                   127.0.0.1:8081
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
| `Documentation/CONTRACTS.md` | no bus binding; the HTTP contract |
| `Documentation/🤝Standards and Protocols/SWITCH_PORTS_ROW.md` | the `ports` vs `ports-vendor` leaf ruling |

## The probe's address

`declared_base()` reads `PODS/POD.manager/MANAGER.Docktor/K8/endpoints.sh` (path derived from the probe's own
location: `SRC/` → stack → `POD.database/` → `PODS/`), joins `\`-continued lines, and takes the port and URI template
of the `emit_endpoint Netbox-App … "NetBox"` row. It never runs the script, so it answers on a bench where docker is
down.

## Who talks to it

- **PLUGIN.NETBOX** (`apkaudio-netbox`): `netbox-agent` publishes retained status leaves, `netbox-sync` writes DCIM
  records — both over `http://Netbox-App:8080`.
- **The OS shell** (browser): Publication's `🗄️ NetBox` button and the NetBox display, through CORS from
  `:8080` / `:8455` with an `Authorization: Token` header.
- **DockTor** `K8/api.sh`, `K8/apps.sh` with `NETBOX_API_TOKEN`.
