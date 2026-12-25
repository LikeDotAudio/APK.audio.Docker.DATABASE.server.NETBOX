# Manual: DATABASE.server.NETBOX

This manual is in Simplified Technical English (ASD-STE100).

## Purpose

This stack runs NetBox, the inventory of the bench. It records sites, racks, devices, interfaces, cables, IP addresses and VLANs. The stack is five upstream containers with no local image.

For the Publication button and the token details, see [Netbox-DCIM-Container.md](Netbox-DCIM-Container.md).

## Before you start

- You need Docker with Compose.
- The network `apk-audio_default` must exist. An APK.audio stack creates it.
- Port 8082 on the loopback address must be free.

WARNING: The default passwords and keys in the compose file are public. Keep the port on 127.0.0.1. To open it wider, first set all `NETBOX_*` secrets.

## Install and start

1. Go to the APK.audio root folder.
2. Run `docker compose -f 'PODS/POD.database/DATABASE.server.NETBOX/Docker/docker-compose.yml' up -d`.
3. Wait some minutes on the first start. NetBox builds its database.
4. Open `http://127.0.0.1:8082/` in a browser.
5. Sign in with the superuser account that the compose file names.

If the command reports that `Netbox-App` is unhealthy on the first start, run the same command again.

## Make an API token

1. Open the user menu.
2. Select **API Tokens**.
3. Make a token. Give it write access only if you must write.
4. Put the token in the variable `NETBOX_API_TOKEN` of your shell.

CAUTION: Do not save a token in a file of this repository.

## Check that NetBox answers

1. Run `python3 SRC/netbox_probe.py` from this repository.
2. Read the exit status.

| Exit status | Meaning |
|---|---|
| 0 | NetBox answered |
| 1 | Nothing answered |
| 2 | It answered and refused, or another service holds the port |
| 3 | No address is known |

![Probe output when the stack is stopped](../%F0%9F%93%B8Shots/probe-stack-stopped.png)

*Real output of `python3 SRC/netbox_probe.py` with the stack stopped. The probe names the missing network and the start command.*

## Check the API after an upgrade

1. Set `NETBOX_API_TOKEN`.
2. Run `python3 SRC/api_contract.py`.

The script reads one row from each list that the NetBox plugin uses.

## Run the tests

1. Run `python3 -m unittest discover -s SRC/tests -v`.

The tests use a stub NetBox. Docker is not necessary.

![Unit test output](../%F0%9F%93%B8Shots/unit-tests.png)

*Real output of the unit tests.*

## The NetBox screen

The web interface is the upstream NetBox interface. This repository does not change it. Read the NetBox documentation for its screens.

## Troubleshooting

| Problem | Cause | Action |
|---|---|---|
| `up` fails for `Netbox-App` | The first start still migrates | Run `docker logs -f Netbox-App`, then `up -d` again |
| Probe status 1 | The stack is stopped or the network is missing | Start an APK.audio stack, then this stack |
| Probe status 2 | Another service holds port 8082 | Run DockTor `K8/free-ports.sh --list` |
| API reply 403 | No token, or the token is read only | Make a token with the correct access |
| A token stops working after a change of the pepper | The pepper is part of the token | Make a new token |
| Jobs stay `pending` | The worker is stopped or its queue process is dead | Check `rq-workers-running` in the probe output |

## Limits

- The stack publishes one port, on the loopback address only.
- The stack has no connection to the MQTT broker.
- The stack has no TLS.
