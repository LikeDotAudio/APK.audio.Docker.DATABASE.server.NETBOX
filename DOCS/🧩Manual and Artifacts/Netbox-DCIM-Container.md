# The NetBox container — the bench's inventory of record

`APK:DOCKERS/Server:Netbox/` runs [NetBox](https://github.com/netbox-community/netbox)
as a stack of its own: **five upstream containers, no Dockerfile, no bind mount,
one address on loopback**. It answers the question this repository asks
constantly and had nowhere to write down — *what is on the bench, and where* —
in the vocabulary the rest of the industry already uses: sites, racks, devices,
interfaces, cables, IP addresses, VLANs.

It is driven by the container manager like every other stack here, so it comes
up with the bench and a panic restores it. That decision, and its price, is
written at `for_each_stack` in
`APK:DOCKERS/DockTor/SRC/docker scripts/_common.sh`.

---

## Starting it

```sh
docker compose -f 'APK:DOCKERS/Server:Netbox/Docker/docker-compose.yml' up -d
xdg-open http://127.0.0.1:8081/                          # admin / admin
python3 'APK:DOCKERS/Server:Netbox/SRC/netbox_probe.py'      # is it there
```

…or nothing at all: `./'APK:DOCKERS/DockTor/SRC/APK.audio:mount.sh'`
brings it up with the rest of the bench.

**First boot runs the database migrations and takes minutes, not seconds.** The
web container's healthcheck has a 90-second grace for exactly that, and the
worker waits on the web container being healthy. A `docker compose up -d` that
returns `dependency failed to start: container Netbox-App is unhealthy` on a
cold volume has usually not failed — it has run out of patience while the
migrations were still going. Watch `docker logs -f Netbox-App`, then run the
same `up -d` again.

## What the five containers are

| Container | Image | What it is |
|---|---|---|
| `Netbox-App` | `netboxcommunity/netbox` | The web application. Granian, WSGI, `8080` inside, published on `127.0.0.1:8081` |
| `Netbox-Worker` | the same image | `manage.py rqworker`. Drains the job queue — webhooks, scripts, reports |
| `Netbox-Postgres` | `postgres:18-alpine` | **The inventory.** The one thing here that is not replaceable |
| `Netbox-Valkey` | `valkey/valkey` | The job queue. `--appendonly yes`, persisted |
| `Netbox-Valkey-Cache` | `valkey/valkey` | The cache. Deliberately *not* persisted |

The two Valkeys look like duplication and are not: a queue whose jobs evaporate
on restart is a queue nobody ran, and a cache that survives a restart is a cache
holding answers to questions nobody asked any more. One instance cannot hold
both policies. `REDIS_DATABASE=0` and `REDIS_CACHE_DATABASE=1` are what make
them look like they could.

**The arrangement is upstream's, not ours.** The services, the healthchecks and
the worker's command line follow
[netbox-docker](https://github.com/netbox-community/netbox-docker) 5.1.0.
`APK:DOCKERS/Server:Netbox/SRC/upstream.json` is the pin — image tags, digests, the
date they were measured, and the list of what we deliberately changed. A
difference from upstream that carries no comment at its own line is a mistake,
not a decision.

## Getting at it

| Question | How |
|---|---|
| Is it up? | `python3 'APK:DOCKERS/Server:Netbox/SRC/netbox_probe.py'` |
| Where does it answer? | `./'APK:DOCKERS/DockTor/SRC/docker scripts/endpoints.sh' Netbox-App` |
| What routes does it have? | `./'…/docker scripts/api.sh' Netbox-App` (needs a token) |
| Is the queue being worked? | `./'…/docker scripts/apps.sh' Netbox-App` (needs a token) |
| The database, by hand | `./'…/docker scripts/exec.sh' Netbox-Postgres psql -U netbox` |

### The token

Everything except the login page requires a login, which is why three of the
rows above say *needs a token*. Mint one in the UI — user menu → API Tokens —
and export it:

```sh
export NETBOX_API_TOKEN='nbt_…'
```

NetBox 4.7 shows the header as `Bearer nbt_<key>.<token>`; both that and the
older `Token <token>` form are accepted, and the bench tools send the second.

Without a token those tools say so in a row rather than printing nothing — a
bench nobody minted a token on is not a broken bench. What they cannot do is
guess, and the one number worth having is `rq-workers-running`: `Netbox-Worker`
can be a running, healthy container whose rqworker is dead, and every symptom of
that arrives hours later in the UI as a job that says `pending` for ever.

## Filing a service report onto it

The shell's **Publication** display — stage 12, `PUBLISH` — has a third button
beside `🖨️ PDF` and `🌐 WordPress`: **`🗄️ NetBox`**. It files the report you are
looking at as a **journal entry** on a device or a site, with every photograph
in it attached to that same object. The next person who opens the device in
NetBox finds the report on it, which is the point: a service report about a
thing belongs on the thing.

| | |
|---|---|
| What is written | one `extras/journal-entries/` POST, plus one `extras/image-attachments/` POST per unique picture |
| Where it lands | the `dcim.device` or `dcim.site` picked in the toolbar select |
| What the entry holds | the report flattened to Markdown — headings, prose, tables, verdicts, and the pictures as links to the attachments |
| Its `kind` | read off the report's own verdict: `pass → success`, `fail → danger`, `warn → warning`, everything else `info` |
| The code | `APK:OS/Publication/publish-out/publish-netbox.js`, gated by `./.apk.scripts/check.sh publish-netbox` |
| Reading it back | the **NetBox** display, on the same `12 · Publish` band |

**The token is not the bench's token.** The key the bench tools export is the
read half of a pair, and NetBox answers **403** to a POST made with it. Mint a
second one, write-enabled, in the UI. It is pasted into the browser when the
button is first pressed and kept in **that browser's** localStorage — never on
the bus, never sent to the APK.audio server, never written into this
repository, and revocable on the API Tokens page that issued it.

### The window on the other side

`12 · Publish` carries two cards, and they are the two halves of the stage: 📡 **Publication**
writes the report, 🗃️ **NetBox** reads back what landed. The NetBox window shows the stack's own
answer about itself — version, and the `rq-workers-running` number that is the only way to tell a
healthy `Netbox-Worker` container from one whose rqworker is dead — beside four counts (sites,
racks, devices, journal entries) and every journal entry newest first. An entry filed from this
shell is marked 📡, because `publishReportToNetBox` writes the report's title as the first `# `
line and an entry typed into the NetBox UI has no such line.

**The window writes nothing.** It is a reading instrument; the only surface here that writes is
Publication's button, which is where somebody is standing when they have a report to file. Both
halves take their address and token from the same
`APK:OS/NetBox/netbox-client/` —
one NetBox, one opinion about where it is, and one spelling of the `Authorization` header, which
`audit_netbox_alignment.py --section A` holds to one per language.

**It is the browser that connects, so the origin has to be allowed.** This is
the only surface here that is a page rather than a program on this host, which
is why `docker-compose.yml` carries a `CORS_ORIGIN_WHITELIST` naming the shell's
four spellings of one origin — `http`/`https` × `127.0.0.1`/`localhost` on
`8080`. A request from anywhere else is refused by the browser before NetBox
sees it, and the display says so in those words. **Editing that line needs a
`docker compose … up -d`**: an environment variable is read when the container
starts and a running NetBox does not notice the file changing.

## Two things that will cost an afternoon if nobody says them

**`SECRET_KEY` and `API_TOKEN_PEPPER_1` must be at least 50 characters, and the
refusal is reported as a database timeout.** The entrypoint probes Postgres by
importing Django, so *any* configuration error surfaces as

```
django.core.exceptions.ImproperlyConfigured: Invalid pepper 1: Pepper must be at least 50 characters in length.
⏳ Waiting on DB... (0s / 30s)
❌ Waited 30s or more for the DB to become ready.
```

A NetBox that will not start against a Postgres whose own healthcheck is green
is this. It is not the database.

**Changing `API_TOKEN_PEPPER_1` invalidates every API token already minted.**
NetBox hashes tokens with it. Rotating it is a deliberate act with a
consequence, not a config tidy-up.

## Security posture

The single published port is `127.0.0.1` only, and the stack ships as
`admin` / `admin`. **Those are one decision, not two.** The bench's premise is
that an address the dashboard lists is an address that opens; a login page
nobody can get past would make the row a lie.

The default was `DEV.NETBOX.ADMIN` until 2026-09-07 and the change is not a
weakening — that string sat in the same public compose file, so it protected
nothing from anyone who could reach the port. What it did cost was a lookup:
a person at the login page had to go and read a YAML file to get in. `admin` /
`admin` removes that step and states the posture honestly. **The security of
this stack is the loopback bind and this section, never the strength of that
string** — on a bench where `admin`/`admin` would matter, the port is already
published, and publishing it is the same act as exporting real values below.

Changing the line in `docker-compose.yml` does nothing to a stack that has
already booted: the entrypoint creates the superuser only when the username
does not exist, so an existing `admin` keeps whatever password it has. Move it
by hand:

```sh
docker exec Netbox-App /opt/netbox/venv/bin/python \
  /opt/netbox/netbox/manage.py shell -c \
  "from django.contrib.auth import get_user_model as g; \
   u=g().objects.get(username='admin'); u.set_password('admin'); u.save()"
```

Widening the bind means exporting real values first — all of them, in the same
act:

```sh
NETBOX_SUPERUSER_PASSWORD  NETBOX_SECRET_KEY  NETBOX_API_TOKEN_PEPPER
NETBOX_DB_PASSWORD         NETBOX_REDIS_PASSWORD
```

This is the same pairing `Server:Broker:MQTT/mosquitto_local.conf` states for
`allow_anonymous true`, and it fails the same way: half of it is worse than
neither.

What a writer here can do is different in kind from what an unauthenticated
IS-05 `PATCH` on the NMOS bench can do — nobody re-points a stream from
NetBox — but it is not nothing. An inventory that disagrees with the room is an
inventory, and the disagreement is the whole of the damage.

## Where it sits in the ecosystem

NetBox brings its own database and queue, and integrates with the bus via the `apkaudio-netbox` crate (`netbox-agent` and `netbox-sync`). `netbox-agent` holds a broker connection and publishes four retained leaves under `APK.audio/System/Protocols/netbox/Device/{host}/`, while `netbox-sync` maps discovered `DeviceRecord` objects into DCIM records in NetBox using authorized API keys (`APK_NETBOX_API_TOKEN`). Writing into NetBox is a deliberate, credentialed act so that the inventory of record remains trusted and authoritative.
