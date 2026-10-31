# 🔍 Architecture audit — DATABASE.server.NETBOX (2026-10-30)

Audited against the APK.audio multi-repo architecture standard: coupling, boundaries, duplication, contracts.
← [Audits](INDEX.md) · Improvements: [🛣Roadmap/IMPROVEMENTS.md](../%F0%9F%9B%A3Roadmap/IMPROVEMENTS.md)

## Bounded context
The bench's inventory of record (DCIM + IPAM): unmodified NetBox 4.7 in five upstream containers (app, rq worker, Postgres, two Valkeys) under its own compose project `netbox`, published on `127.0.0.1:8082`. The only code is `SRC/netbox_probe.py` (186 lines, stdlib HTTP). 20 tracked files. Read in full: compose, `upstream.json`, probe, `CONTRACTS.md`, smoke.

## Context map
| Talks to | How (topic / endpoint / file / import) | Relationship |
|---|---|---|
| PLUGIN.NETBOX / Plugin-NETBOX-Sync | REST at `http://Netbox-App:8080` over the external network `apk-audio_default` | Supplier. NetBox's REST API is the Published Language, and the plugin is the bus Anti-Corruption Layer ([CONTRACTS.md](../CONTRACTS.md)) |
| APK:OS shell (Publication display), WEB.OsApi | browser CORS calls with `Authorization: Token`, from origins `:8080`/`:8455` (`Docker/docker-compose.yml`, `CORS_ORIGIN_WHITELIST`). WEB.OsApi default `NETBOX_URL=http://127.0.0.1:8082` (`WEB.OsApi/SRC/server.py:4790`) | Customer–Supplier |
| MANAGER.Docktor | `K8/endpoints.sh` `emit_endpoint Netbox-App … 8082` rows (a consumer of this repo's compose `ports:` line). `K8/_common.sh` `NETBOX_COMPOSE_FILE` | Customer of the published port |
| DATABASE.volume.Log-STORAGE | `apk-audio-logs` declared identical to the owner's bind (not external) | Conformist |
| netbox-community upstream | image tags and digests in `SRC/upstream.json` | Conformist (deliberately unmodified) |
| MQTT bus | none ([CONTRACTS.md](../CONTRACTS.md)) | — |

## Scorecard
| Category | Score (0–3) | Finding |
|---|---|---|
| Coupling & Cohesion | 2 | Delivered 2026-10-30: the probe reads only this repo (`--netbox` > `$NETBOX_URL` > its own compose line) and the log volume no longer must pre-exist. Left: DockTor's three hand rows, which its owner deletes once the labelled container is recreated; the network stays external by design. |
| Boundary Integrity | 3 | NetBox is used unmodified behind its own REST API. The bus face is a separate ACL repo (PLUGIN.NETBOX), Postgres is not published, and nothing exposes the DB schema. Loopback-only bind, CORS allow-list, no credentials over CORS |
| Duplication Control | 3 | App and worker share one `x-netbox-env` anchor; the port has one source. |
| Testing & Contracts | 3 | 19 unit tests (probe exit codes, address rule, contract checker) against a stub; `api_contract.py` pins the REST shapes PLUGIN.NETBOX parses, run on every bump. |
| Change management | 3 | `SRC/upstream.json` pins tag plus digest, records the measured date, and gives an explicit bump recipe ending in the API contract check, including the Postgres major-version `pg_upgrade` warning. Volume names are pinned against project renames |
Score key: 3 meets the standard · 2 minor gaps · 1 significant gaps · 0 absent / violated.

## Findings
1. **Good: the upstream pin is exemplary.** `SRC/upstream.json` records image digests, what was taken from and dropped from netbox-docker, and a step-by-step bump procedure. The compose header says a difference from upstream without a comment is a mistake.
2. **Good: boundaries and security posture.** Postgres has no published port. Two Valkeys hold different persistence policies (queue `--appendonly yes`, cache not persisted). Passwords are read inside the container (`$$VALKEY_PASSWORD`). The CORS whitelist has no `ALLOW_ALL` and no credentials, and `RELEASE_CHECK_URL: ""` stops the phone-home. The dev superuser and secrets in a public repo are made safe only by the loopback bind, and the compose file says the two move together.
3. **Waiting on DockTor (handoff filed): its three Netbox-App rows.** This repo's compose `ports:` line is the one source and the probe reads only it. PLUGIN.NETBOX (a2d25ee) and WEB.OsApi (accd14c) no longer restate the port. Netbox-App now self-describes with `audio.apk.endpoint` labels (held to the `ports:` line by a unit test), so DockTor's `emit_endpoint` rows print nothing for it once the container is recreated, and are then deleted by DockTor's owner.
4. **Kept by design: `apk-audio_default` is `external: true`.** The network is apk-audio's; declaring it here would make the `netbox` project its creator. The probe now names it when it is missing (see ARCHITECTURE.md, "The probe's address").

Delivered findings (probe reading DockTor's tree, the external log volume, duplicated env blocks, no API-version contract, no probe tests) are recorded in [🌍Publishing/DELIVERY.md](../%F0%9F%8C%8DPublishing/DELIVERY.md#delivered-from-the-2026-10-30-audit).
