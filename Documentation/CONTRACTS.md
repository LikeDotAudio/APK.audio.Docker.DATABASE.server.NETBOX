# Contract Bindings — `DATABASE.server.NETBOX`

Part of the **APK.audio** contracts framework (`contracts/` at the APK.audio repository root:
`@apkaudio/contracts` for TypeScript, `apkaudio-contracts` for Rust, `apkaudio_contracts` for Python).

The full contract page is [🤝Standards and Protocols/CONTRACTS.md](%F0%9F%A4%9DStandards%20and%20Protocols/CONTRACTS.md). This page is the short statement of the bus binding.

---

## This stack has no bus binding

Nothing in this repository connects to the MQTT broker. The five containers are unmodified upstream
images (`Docker/docker-compose.yml`) and `SRC/netbox_probe.py` speaks HTTP only. So there is no
`APK.audio/System/Protocols/DATABASE.server.NETBOX/...` mailbox, and nothing here publishes or
subscribes to one.

## Where NetBox meets the bus

The bus face of NetBox is a separate stack, `PODS/POD.THICK/PLUGINS/PLUGIN.NETBOX`
(crate `apkaudio-netbox`, containers `Plugin-NETBOX` and `Plugin-NETBOX-Sync`). It reaches
`http://Netbox-App:8080` over the `apk-audio_default` network and owns whatever topics it publishes
under `APK.audio/System/Protocols/netbox/...`. Its contract is documented in that repository.

## The contract this stack does keep

- **HTTP on `127.0.0.1:8082`** → container `8080`. `/login/` is the only anonymous page; `/api/` and
  `/graphql/` require a token sent as `Authorization: Token <key>`.
- **The address is declared once**, in this stack's `Docker/docker-compose.yml` `ports:` line
  (`"127.0.0.1:8082:8080"`). The probe reads it; the OS shell's fallback `OS.NETBOX_DEFAULT_ADDR` is held to it by the root `check.sh netbox-port`.
- **The REST shapes PLUGIN.NETBOX parses** are written down in `SRC/api_contract.json` and checked against a live
  NetBox by `SRC/api_contract.py` on every `upstream.json` bump: `/api/status/` (`netbox-version`, `django-version`,
  `python-version`, `rq-workers-running`, `plugins`) and `{count, results}` with the row fields of each list route,
  NetBox major 4.

## Validation

The contracts validator runs from the repository root: `npm --prefix contracts run validate`.
It has nothing of this stack's to check.
