# Smoke test — DATABASE.server.NETBOX

Is `DATABASE.server.NETBOX` deployed? Written by `.apk.scripts/smoke.py` from the module's own shape; what each check means is in that script's header.

← [Wiki home](../README.md)

**✅ PASS** — 6/6 checks, since 2026-10-30 14:35 EDT

| Check | Target | Result | Detail |
|---|---|---|---|
| pushed | [APK.audio.Docker.DATABASE.server.NETBOX](https://github.com/LikeDotAudio/APK.audio.Docker.DATABASE.server.NETBOX.git) | ✅ | HEAD is on origin |
| container | `Netbox-App` | ✅ | running, healthy |
| container | `Netbox-Postgres` | ✅ | running, healthy |
| container | `Netbox-Valkey` | ✅ | running, healthy |
| container | `Netbox-Valkey-Cache` | ✅ | running, healthy |
| container | `Netbox-Worker` | ✅ | running, healthy |

Re-run: `python3 .apk.scripts/smoke.py PODS/POD.database/DATABASE.server.NETBOX`

<!-- smoke:sig 3fcd175642e7 since 2026-10-30 14:35 EDT -->
