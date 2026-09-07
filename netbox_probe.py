#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""One question, asked over HTTP: is there a NetBox there, and what is it holding?

    python3 'APK:DOCKERS/Server:Netbox/netbox_probe.py'
    python3 '…/netbox_probe.py' --token "$NETBOX_API_TOKEN"
    python3 '…/netbox_probe.py' --netbox http://10.0.0.9:8081

TWO ANSWERS, AND THE SECOND ONE NEEDS A CREDENTIAL. `/login/` is the only page an
unauthenticated client may see, so a run without a token can prove the
application is answering and nothing more — that is the healthcheck's question and it is a
real one. `/api/status/` is the interesting one (version, plugins, and how many
rq workers are actually running) and it needs a token, because this stack does
not offer anonymous reads of the inventory and should not.

MINT THE TOKEN IN THE UI, do not invent one here: log in at the address below
and use the user menu's API Tokens page. Export it as NETBOX_API_TOKEN and
`docker scripts/apps.sh` will read the same address this does.

    0  it answered
    1  nothing answered — the stack is down, or it is not at this address
    2  it answered and refused — a credential problem, which is not an outage
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

# The address docker-compose.yml publishes. Spelled here and there and nowhere
# else; `docker scripts/endpoints.sh` is what the dashboard reads.
DEFAULT_NETBOX = "http://127.0.0.1:8081"

UP_COMMAND = ("docker compose -f 'APK:DOCKERS/Server:Netbox/docker-compose.yml' up -d")


def get(url, token, timeout):
    """(status, body) for one GET. A 4xx is an ANSWER — the caller decides."""
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Token " + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, answer.read(200_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read(200_000).decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser(prog="netbox_probe")
    ap.add_argument("--netbox", default=DEFAULT_NETBOX,
                    help=f"base URL (default {DEFAULT_NETBOX})")
    ap.add_argument("--token", default=os.environ.get("NETBOX_API_TOKEN", ""),
                    help="API token; defaults to $NETBOX_API_TOKEN")
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args()

    base = args.netbox.rstrip("/")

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
        print("   ./'APK:DOCKERS/Docker:Management/docker scripts/free-ports.sh' --list")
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
