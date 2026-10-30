#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Full text in LICENSE at the root.
"""One question over HTTP: is there a NetBox there, and what is it holding?

    python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/netbox_probe.py'
    python3 '…/netbox_probe.py' --token "$NETBOX_API_TOKEN"
    python3 '…/netbox_probe.py' --netbox http://10.0.0.9:8082

TWO ANSWERS, AND THE SECOND NEEDS A CREDENTIAL. /login/ is the only page an
unauthenticated client may see, so a run without a token proves the application
is answering and nothing more. /api/status/ is the interesting one (version,
plugins, and how many rq workers are actually running).
Mint the token in the UI (user menu → API Tokens) and export NETBOX_API_TOKEN;
apps.sh reads the same address this does.
    0  it answered
    1  nothing answered — the stack is down, or it is not at this address
    2  it answered and refused — a credential problem, not an outage
    3  this repository does not say where NetBox is
CODE 3 IS THIS PROBE ALONE: 0/1/2 mean the same in the Rust netbox-cli and must
go on doing so, while 3 is a fault only a caller that RESOLVES its address has.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

# DockTor's `K8/endpoints.sh` is the one copy of the port table on the shell
# side, and this is how a program outside the shell reads it. Resolved from
# this file: SRC/ → DATABASE.server.NETBOX/ → POD.database/ → PODS/.
_HERE = os.path.dirname(os.path.abspath(__file__))
_STACK = os.path.dirname(_HERE)
_PODS = os.path.dirname(os.path.dirname(_STACK))
_K8 = os.path.join(_PODS, "POD.manager", "MANAGER.Docktor", "K8")
ENDPOINTS_SH = os.path.join(_K8, "endpoints.sh")
FREE_PORTS_SH = os.path.join(_K8, "free-ports.sh")

UP_COMMAND = "docker compose -f '%s' up -d" % os.path.join(
    _STACK, "Docker", "docker-compose.yml")


def declared_base(path=ENDPOINTS_SH):
    """The base URL NetBox is published on, or None — READ, never spelled.

    THERE IS NO DEFAULT CONSTANT HERE, and its absence is the point: the
    published address was written out in five places, and a port moved in the
    compose file and in endpoints.sh would have left this probe reporting an
    outage at an address nothing was going to answer on.
    THE DECLARED PORT, NOT THE BOUND ONE: endpoints.sh is not RUN — running it
    needs docker, and this probe job is to be answerable on a bench where the
    stack is down. The emit_endpoint row carries the compose-declared fallback
    as its fourth field.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return None
    # A `\`-continued call is one statement; the label and the URI template are
    # on the second line of every emit_endpoint row.
    text = re.sub(r"\\\n\s*", " ", text)
    found = re.search(
        r'emit_endpoint\s+Netbox-App\s+\S+\s+(\d+)\s+\w+\s+"NetBox"\s+"([^"]+)"',
        text)
    if not found:
        return None
    port, template = found.group(1), found.group(2)
    return template.replace("{host}", "127.0.0.1").replace("{port}", port).rstrip("/")


def auth_header(token):
    """`{"Authorization": "Token <key>"}` for a token, `{}` for none.

    THE ONE PYTHON SPELLING OF THIS HEADER: NetBox refuses a MALFORMED header
    with the same 403 it gives an unprivileged token and an anonymous caller, so
    a second spelling points a reader at the permissions page for a missing
    space.
    AN ABSENT TOKEN SENDS NO HEADER AT ALL rather than an empty one, so the 403
    is NetBox own "who are you" and not this file typo.
    """
    return {"Authorization": "Token " + token} if token else {}


def get(url, token, timeout):
    """(status, body) for one GET. A 4xx is an ANSWER — the caller decides."""
    headers = {"Accept": "application/json"}
    headers.update(auth_header(token))
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, answer.read(200_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read(200_000).decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser(prog="netbox_probe")
    ap.add_argument("--netbox", default=None,
                    help="base URL; defaults to the address "
                         "DockTor's K8/endpoints.sh declares")
    ap.add_argument("--token", default=os.environ.get("NETBOX_API_TOKEN", ""),
                    help="API token; defaults to $NETBOX_API_TOKEN")
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args()

    base = args.netbox or declared_base()
    if not base:
        # A MISSING DECLARATION IS A HARD FAILURE, NOT A FALLBACK: quietly
        # guessing 8081 is how this file came to hold a fifth copy of the
        # address in the first place.
        print("❌ [NetBox] no address to ask at. Nothing in")
        print(f"   {ENDPOINTS_SH}")
        print("   declares an `emit_endpoint Netbox-App … \"NetBox\" …` row, "
              "and none was given with --netbox.")
        return 3
    base = base.rstrip("/")

    # 1. Is anything there at all.
    print(f"🌐 [NetBox] GET {base}/login/")
    try:
        status, _ = get(base + "/login/", None, args.timeout)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"❌ [NetBox] {exc}")
        print(f"   {UP_COMMAND}")
        return 1
    print(f"  ⮜ {status}")
    if status != 200:
        # It answered, so something is listening — but not with the login page.
        # Reported as reachable-and-wrong rather than as down: different
        # problems with different next steps.
        print("⚠️  [NetBox] something answered and it was not the login page. "
              "Another service may hold this port:")
        print(f"   '{FREE_PORTS_SH}' --list")
        return 2

    # 2. What is it holding. Needs the credential.
    if not args.token:
        print("↩️  [NetBox] no token, so /api/status/ was not asked. The web "
              "application is up; nothing here can say what is in it.")
        print("   Mint one at %s/user/api-tokens/ and export NETBOX_API_TOKEN."
              % base)
        return 0

    print(f"🌐 [NetBox] GET {base}/api/status/")
    try:
        status, body = get(base + "/api/status/", args.token, args.timeout)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"❌ [NetBox] {exc}")
        return 1
    print(f"  ⮜ {status}")
    if status in (401, 403):
        print("🔒 [NetBox] the token was refused. A token minted before "
              "API_TOKEN_PEPPER_1 changed cannot be read back — mint another.")
        return 2
    if status != 200:
        print(body[:2000])
        return 2

    try:
        document = json.loads(body)
    except ValueError:
        print("⚠️  [NetBox] /api/status/ did not answer JSON")
        print(body[:2000])
        return 2

    print("✅ [NetBox] %s · Django %s · Python %s"
          % (document.get("netbox-version", "?"),
             document.get("django-version", "?"),
             document.get("python-version", "?")))
    workers = document.get("rq-workers-running")
    # ZERO WORKERS IS THE FAILURE THIS PROBE EXISTS FOR. Netbox-Worker can be a
    # running container with a dead rqworker inside it, and every symptom of
    # that is in the UI hours later as a job that never finished.
    print("%s [NetBox] %s rq worker(s) running"
          % ("✅" if workers else "⚠️ ", workers if workers is not None else "?"))
    plugins = document.get("plugins") or {}
    print("   plugins: %s" % (", ".join(sorted(plugins)) if plugins else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
