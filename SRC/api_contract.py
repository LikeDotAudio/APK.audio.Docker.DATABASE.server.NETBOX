#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Full text in LICENSE at the root.
"""Does this NetBox still answer the shapes PLUGIN.NETBOX parses?

    NETBOX_API_TOKEN=… python3 'PODS/POD.database/DATABASE.server.NETBOX/SRC/api_contract.py'
    python3 '…/api_contract.py' --netbox http://127.0.0.1:8082 --token …

RUN IT ON EVERY upstream.json BUMP (its `bumping` list says so): the plugin's
own tests stub NetBox, so this is the one check against the real API. It asks
`/api/status/` and every list route in api_contract.json with `?limit=1`
(read-only, one row each) and asserts the fields the plugin reads, and that
the major version is the one the contract was written for.
Exit codes are netbox_probe.py's: 0 the contract holds, 1 nothing answered,
2 it answered and refused or broke the contract, 3 no address.
A token is required — every route here needs one.
"""

import argparse
import json
import os
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netbox_probe  # noqa: E402  (same folder; one address rule, one GET)

CONTRACT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "api_contract.json")
TYPES = {"str": str, "int": int, "dict": dict, "list": list}


def check(base, token, contract, timeout=5.0, get=netbox_probe.get, warnings=None):
    """[problems] for one NetBox — empty means the contract holds.

    `optional` fields that are absent go to `warnings` (a list, if given):
    the plugin falls back to null for them, so they never fail the check.

    Raises OSError/URLError when nothing answers (the caller's exit 1).
    """
    problems = []
    warnings = [] if warnings is None else warnings

    def ask(path):
        status, body = get("%s/api/%s" % (base, path), token, timeout)
        if status in (401, 403):
            raise PermissionError("%s answered %s" % (path, status))
        if status != 200:
            problems.append("%s answered %s" % (path, status))
            return None
        try:
            return json.loads(body)
        except ValueError:
            problems.append("%s did not answer JSON" % path)
            return None

    spec = contract["status"]
    document = ask(spec["path"])
    if isinstance(document, dict):
        for field, kind in spec["fields"].items():
            if not isinstance(document.get(field), TYPES[kind]):
                problems.append("status/: `%s` is not a %s (got %r)"
                                % (field, kind, document.get(field)))
        for field in spec.get("optional", []):
            if field not in document:
                warnings.append("status/: `%s` is absent (the plugin reads it as null)" % field)
        version = str(document.get("netbox-version", ""))
        if version.split(".")[0].lstrip("v") != str(contract["netbox_major"]):
            problems.append("status/: netbox-version %s is not major %s — the "
                            "contract was written for that one"
                            % (version, contract["netbox_major"]))

    for path, fields in contract["lists"].items():
        if path == "_":
            continue
        document = ask(path + "?limit=1")
        if not isinstance(document, dict):
            continue
        if not isinstance(document.get("count"), int):
            problems.append("%s: no integer `count`" % path)
        rows = document.get("results")
        if not isinstance(rows, list):
            problems.append("%s: no `results` list" % path)
            continue
        required = fields["required"] if isinstance(fields, dict) else fields
        optional = fields.get("optional", []) if isinstance(fields, dict) else []
        for row in rows[:1]:
            missing = [f for f in required if f not in row]
            if missing:
                problems.append("%s: a row lacks %s" % (path, ", ".join(missing)))
            absent = [f for f in optional if f not in row]
            if absent:
                warnings.append("%s: a row has no %s (the plugin reads null)"
                                % (path, ", ".join(absent)))
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog="api_contract")
    ap.add_argument("--netbox", default=None,
                    help="base URL; same default as netbox_probe.py")
    ap.add_argument("--token", default=os.environ.get("NETBOX_API_TOKEN", ""))
    ap.add_argument("--contract", default=CONTRACT_FILE)
    ap.add_argument("--timeout", type=float, default=5.0)
    args = ap.parse_args(argv)

    base = netbox_probe.resolve_base(args.netbox)
    if not base:
        print("❌ [NetBox] no address: --netbox, $NETBOX_URL or the compose "
              "ports: line")
        return 3
    if not args.token:
        print("🔒 [NetBox] the contract routes all need a token: export "
              "NETBOX_API_TOKEN (mint one at %s/user/api-tokens/)" % base)
        return 2
    with open(args.contract, encoding="utf-8") as handle:
        contract = json.load(handle)

    print("🌐 [NetBox] checking %s against %s" % (base, args.contract))
    try:
        warnings = []
        problems = check(base, args.token, contract, args.timeout, warnings=warnings)
    except PermissionError as refused:
        print("🔒 [NetBox] %s — the token was refused" % refused)
        return 2
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print("❌ [NetBox] %s" % exc)
        return 1
    for warning in warnings:
        print("⚠️  %s" % warning)
    for problem in problems:
        print("❌ %s" % problem)
    if problems:
        return 2
    print("✅ [NetBox] status/ and %d list routes answer what PLUGIN.NETBOX "
          "parses" % (len(contract["lists"]) - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
