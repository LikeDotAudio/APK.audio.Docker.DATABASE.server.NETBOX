# Principles — DATABASE.server.NETBOX

What this stack keeps, and where. Ecosystem rules are cited, not copied: the root
[Dockers doctrine](../../../../../Documentation/🏛Philosophy/Dockers/readme.Dockers.md) (laws 4, 7, 8 below are its numbers).

| Principle | Kept by |
|---|---|
| **The recipe is upstream's; only the decisions are ours.** Five services in the netbox-docker 5.1.0 arrangement, pinned by tag and digest; every local difference carries a comment at its own line. | `SRC/upstream.json` (`the_recipe_is_not_ours`), `Docker/docker-compose.yml:1-29` |
| **Nothing built, nothing bind-mounted** (law 8). Configuration is environment only; a file would come from a Dockerfile, never a host path. | no Dockerfile; every setting is `${NETBOX_*:-default}` in `Docker/docker-compose.yml` |
| **Third-party software gets its own project** (law 4) — `--remove-orphans` under a shared project could take the inventory. | `name: netbox`, `Docker/docker-compose.yml:31` |
| **State in volumes pinned by name** (law 7) — a rename cannot re-point the inventory at an empty volume. | `volumes:` block, `Docker/docker-compose.yml:318-336` |
| **The loopback bind and the dev credentials are one decision.** `ALLOWED_HOSTS=*`, public secrets and the `APKaudio / APKaudio1234!` superuser are acceptable only because the one port is `127.0.0.1`. | `- "127.0.0.1:8082:8080"` at `Docker/docker-compose.yml:156`; superuser comment above `:104` |
| **A login page nobody can pass is a lie in the dashboard**, so a superuser is created on first boot (upstream skips it); the worker never races it. | `SKIP_SUPERUSER` at `:104` (app) and `:215` (worker) |
| **A lifetime per policy.** The queue persists, the cache does not — two Valkeys, not two DB numbers. | `--appendonly yes` at `:275`; `netbox-redis-cache` has no volume |
| **No surprise traffic.** No release check phoning GitHub; CORS names the shell's origins instead of allowing all. | `RELEASE_CHECK_URL: ""` at `:141`, `CORS_ORIGIN_WHITELIST` at `:133` |
| **Read the address, never spell it.** The probe has no default URL; it reads this stack's own compose `ports:` line (after `--netbox` / `$NETBOX_URL`) and refuses (exit 3) rather than guess. It reads no other repository. | `declared_base()` at `SRC/netbox_probe.py:46`, `return 3` at `:119` |
| **Reachable-and-wrong is not down.** Nothing answering (1) is a different fault from answering wrongly (2); zero rq workers is the failure the probe exists for. | `main()` at `SRC/netbox_probe.py:100-182` |
| **One spelling of the auth header per language.** | `auth_header()` at `SRC/netbox_probe.py:75`; `netbox_auth_header` in DockTor's `K8/_common.sh` |

## Where the code bends a rule

- **The port is one fact, one source, several consumers**: the compose `ports:` line is the source; three `emit_endpoint Netbox-App` rows in
  `PODS/POD.manager/MANAGER.Docktor/K8/endpoints.sh`, `DEFAULT_BASE` in `PLUGIN.NETBOX/SRC/apkaudio-netbox/src/api.rs`,
  that crate's `config.ini` `address`, and `WEB.OsApi` `server.py`'s `NETBOX_URL` default. The root
  `./.apk.scripts/check.sh netbox-port` lane reads the compose port and fails on any copy that disagrees.
- **No host port is reserved.** Until 2026-10-30 this was `127.0.0.1:8081`; an unrelated host service took that port
  while `Netbox-App` was exited, so the stack moved to `8082` rather than evict a service that is not ours.
- **The apk-audio network stays external.** `apk-audio_default` belongs to the apk-audio stacks; this project only
  joins it (Netbox-App alone), so it is `external: true` and must exist first. Declaring it here would make the
  `netbox` project its creator and owner. The probe names it when it is missing (`network_hint()`).
