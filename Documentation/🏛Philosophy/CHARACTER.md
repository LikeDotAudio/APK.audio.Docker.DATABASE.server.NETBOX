# Character: DATABASE.server.NETBOX

This stack is a guest host. It runs other people's software, changes as little as possible, and says out loud each change it makes.

## What it cares about

- **The recipe is not ours.** `SRC/upstream.json` records tags, digests, the measure date and each deliberate difference (key `the_recipe_is_not_ours`).
- **The inventory survives.** It has its own compose project, because, in the words of the compose header, "--remove-orphans is a weapon under a shared project".
- **Exact failure.** The probe separates "nothing answered" from "answered and refused", and gives "no address" its own code.

## Voice

Comments argue. Examples from `Docker/docker-compose.yml` and `SRC/netbox_probe.py`:

- "THE LOOPBACK BIND AND THE DEV CREDENTIALS ARE A PAIR."
- "TWO VALKEYS, not one with two database numbers: ... a job that evaporates on restart is a job nobody ran"
- "THERE IS NO DEFAULT CONSTANT HERE, and its absence is the point"
- "A MISSING DECLARATION IS A HARD FAILURE, NOT A FALLBACK: quietly guessing 8081 is how this file came to hold a fifth copy of the address in the first place."

## Odd choices and scars

- **The port moved.** It was 8081. On 2026-10-30 `Netbox-App` had exited and another host service took the port. The stack moved to 8082 and did not evict that service.
- **A superuser is created on first boot**, although upstream skips it, because a login page nobody can pass is useless.
- **One header spelling.** NetBox gives the same 403 for a bad header, a weak token and no token, so `auth_header` is the one Python spelling.
