#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""One question, asked over HTTP: is there a NetBox there, and what is it holding?

    python3 'APK:DOCKERS/Server:Netbox/SRC/netbox_probe.py'
    python3 '…/netbox_probe.py' --token "$NETBOX_API_TOKEN"
    python3 '…/netbox_probe.py' --netbox http://10.0.0.9:8081

TWO ANSWERS, AND THE SECOND ONE NEEDS A CREDENTIAL. `/login/` is the only page an
unauthenticated client may see, so a run without a token can prove the
application is answering and nothing more — that is the healthcheck's question and it is a
real one. `/api/status/` is the interesting one (version, plugins, and how many
rq workers are actually running) and it needs a token, because this stack does
not offer anonymous reads of the inventory and should not.

MINT THE TOKEN IN THE UI, do not invent one here: log in at the address this
probe prints and use the user menu's API Tokens page. Export it as
NETBOX_API_TOKEN and `docker scripts/apps.sh` will read the same address this
does — because both of them now read it out of the same file.

    0  it answered
    1  nothing answered — the stack is down, or it is not at this address
    2  it answered and refused — a credential problem, which is not an outage
    3  this repository does not say where NetBox is

CODE 3 IS THIS PROBE'S ALONE and does not fork the vocabulary the Rust
`netbox-cli` mirrors. 0 · 1 · 2 mean the same thing in both programs and must
go on doing so; 3 is a fault only a caller that RESOLVES its address can have,
and the crate compiles its own in. See `declared_base()` below.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

# `docker scripts/endpoints.sh` is the one copy of the port table on the shell
# side, and this is how a program outside the shell reads it. Two directories
# up is `APK:DOCKERS/`, which both this stack and the management scripts sit
# under, so the walk stays inside one top-level folder.
ENDPOINTS_SH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "Docker:Management", "docker scripts", "endpoints.sh")

UP_COMMAND = ("docker compose -f 'APK:DOCKERS/Server:Netbox/Docker/docker-compose.yml' up -d")


def declared_base(path=ENDPOINTS_SH):
    """The base URL NetBox is published on, or None — READ, never spelled.

    THERE IS NO DEFAULT CONSTANT HERE ANY MORE, and its absence is the point —
    it is why this file no longer turns up in section B of
    `.apk.scripts/audit_netbox_alignment.py`. The published address was written
    out in five places on 2026-09-07 and this file was one of them; a port moved
    in the compose file and in `endpoints.sh` would have left this probe
    reporting an outage at an address nothing was ever going to answer on. So
    the declaration is read out of the shell file that the dashboard, `apps.sh`
    and `api.sh` all already resolve through.

    THE DECLARED PORT, NOT THE BOUND ONE. `endpoints.sh` is not RUN — running it
    needs docker, and this probe's whole job is to be answerable on a bench
    where the stack is down. Its `emit_endpoint` row carries the compose-declared
    fallback port as its fourth field, which is exactly the address to ask at
    when nothing is bound.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return None
    # A `\`-continued call is one statement; the label and the URI template are
    # on the second line of every emit_endpoint row in that file.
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

    THE ONE PYTHON SPELLING OF THIS HEADER in this repository — `api.sh` takes
    the shell half's, `apps.sh` curls it, and nothing else writes the two words.
    NetBox refuses a MALFORMED header with 403, which is the same code it gives
    an unprivileged token and the same code it gives an anonymous caller, so a
    second spelling is a second way to point a reader at the permissions page
    for what is actually a missing space. PLAN-687.01.

    AN ABSENT TOKEN SENDS NO HEADER AT ALL rather than an empty one, so the 403
    that comes back is NetBox's own "who are you" and not this file's typo.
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
                         "'docker scripts/endpoints.sh' declares")
    ap.add_argument("--token", default=os.environ.get("NETBOX_API_TOKEN", ""),
                    help="API token; defaults to $NETBOX_API_TOKEN")
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args()

    base = args.netbox or declared_base()
    if not base:
        # A MISSING DECLARATION IS A HARD FAILURE, NOT A FALLBACK. Quietly
        # guessing 8081 here is how this file came to hold a fifth copy of the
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
        # Reported as reachable-and-wrong rather than as down, which are
        # different problems with different next steps.
        print("⚠️  [NetBox] something answered and it was not the login page. "
              "Another service may hold this port:")
        print("   ./'APK:DOCKERS/Docker:Management/SRC/docker scripts/free-ports.sh' --list")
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
