# Development ideas: DATABASE.server.NETBOX

Directions that the code and history show. Roadmap items live only in the APK.audio root `roadmap.htm`.

- **Contract check on every upgrade.** `api_contract.py` is the one test against a real NetBox, because the plugin tests use a stub.
- **Labels instead of hand lists.** The stack describes its own endpoints with `audio.apk.*` labels, and DockTor's hand-written rows were removed (2026-10-30).
- **A report belongs on the thing.** The shell's Publication button files a service report as a NetBox journal entry on a device or site.
- **The plugin owns the bus face** (ROAD-3452 versioned this stack 2.0.0). This stack stays unaware of the bus.
- **One button per container** is a limit of the endpoint list: only `Netbox-App` publishes a port (ROAD-3512).
