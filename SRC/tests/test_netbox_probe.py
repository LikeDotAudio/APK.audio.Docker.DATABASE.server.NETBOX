"""netbox_probe.py's exit codes and address rule, and api_contract.py, against a stub NetBox.

    python3 -m unittest discover -s 'PODS/POD.database/DATABASE.server.NETBOX/SRC/tests' -v

Stdlib only; the stub is an http.server on an ephemeral loopback port, so no
NetBox, no docker and no network are needed.
"""
import contextlib
import io
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SRC)
import api_contract  # noqa: E402
import netbox_probe  # noqa: E402

TOKEN = "stub-token"
STATUS = {"netbox-version": "4.7.0", "django-version": "5.2", "python-version": "3.12",
          "rq-workers-running": 1, "plugins": {}}
STATUS = dict(STATUS, **{"netbox-full-version": "4.7.0-Docker-5.1.0", "hostname": "nb"})
ROWS = {
    "dcim/sites/": {"id": 1, "name": "Bench", "slug": "bench", "status": {}, "device_count": 1, "rack_count": 1},
    "dcim/racks/": {"id": 1, "name": "R1", "u_height": 42, "site": {}, "status": {}, "device_count": 1},
    "dcim/devices/": {"id": 1, "name": "visa:x", "serial": "US1", "asset_tag": "visa:x", "status": {},
                      "site": {}, "rack": None, "position": None, "role": {}, "device_type": {}, "primary_ip": None},
    "ipam/ip-addresses/": {"id": 1, "address": "10.0.0.2/24", "family": {"value": 4}, "status": {},
                           "dns_name": "", "assigned_object": None},
}


class Stub(BaseHTTPRequestHandler):
    login_status = 200
    status_doc = STATUS
    rows = ROWS

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/login/":
            return self.reply(self.login_status, "<html>login</html>", "text/html")
        if self.headers.get("Authorization") != "Token " + TOKEN:
            return self.reply(403, json.dumps({"detail": "no"}))
        if path == "/api/status/":
            return self.reply(200, json.dumps(self.status_doc))
        route = path[len("/api/"):]
        row = self.rows.get(route)
        return self.reply(200, json.dumps({"count": 1 if row else 0,
                                           "results": [row] if row else []}))

    def reply(self, status, body, kind="application/json"):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def stub(**overrides):
    handler = type("S", (Stub,), overrides)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield "http://127.0.0.1:%d" % server.server_port
    finally:
        server.shutdown()
        server.server_close()


def closed_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run(main, *argv, env=None):
    out = io.StringIO()
    with mock.patch.dict(os.environ, env or {}, clear=True), contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class ProbeExitCodes(unittest.TestCase):
    def test_0_login_answers_no_token(self):
        with stub() as base:
            code, out = run(netbox_probe.main, "--netbox", base)
        self.assertEqual(code, 0, out)
        self.assertIn("no token", out)

    def test_0_status_with_token(self):
        with stub() as base:
            code, out = run(netbox_probe.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 0, out)
        self.assertIn("4.7.0", out)
        self.assertIn("1 rq worker(s)", out)

    def test_1_nothing_answers(self):
        with mock.patch.object(netbox_probe, "network_hint", return_value=None):
            code, out = run(netbox_probe.main, "--netbox", "http://127.0.0.1:%d" % closed_port(),
                            "--timeout", "1")
        self.assertEqual(code, 1, out)
        self.assertIn("docker compose -f", out)

    def test_1_names_a_missing_network(self):
        missing = mock.Mock(return_value=mock.Mock(returncode=1))
        with mock.patch.object(netbox_probe.subprocess, "run", missing):
            code, out = run(netbox_probe.main, "--netbox", "http://127.0.0.1:%d" % closed_port(),
                            "--timeout", "1")
        self.assertEqual(code, 1, out)
        self.assertIn("apk-audio_default does not exist", out)

    def test_2_not_the_login_page(self):
        with stub(login_status=404) as base:
            code, out = run(netbox_probe.main, "--netbox", base)
        self.assertEqual(code, 2, out)

    def test_2_token_refused(self):
        with stub() as base:
            code, out = run(netbox_probe.main, "--netbox", base, "--token", "wrong")
        self.assertEqual(code, 2, out)
        self.assertIn("refused", out)

    def test_3_no_address_anywhere(self):
        with tempfile.TemporaryDirectory() as empty, \
                mock.patch.object(netbox_probe, "COMPOSE_FILE", os.path.join(empty, "none.yml")):
            code, out = run(netbox_probe.main)
        self.assertEqual(code, 3, out)


class AddressRule(unittest.TestCase):
    def test_reads_this_repos_compose_line(self):
        self.assertEqual(netbox_probe.declared_base(), "http://127.0.0.1:8082")

    def test_endpoint_labels_name_the_published_port(self):
        # The audio.apk.endpoint.* labels DockTor reads restate the port; they
        # must name the one the ports: line publishes.
        import re
        with open(netbox_probe.COMPOSE_FILE, encoding="utf-8") as handle:
            text = handle.read()
        labels = re.findall(r'audio\.apk\.endpoint\.\d+: "\w+ (\S+)', text)
        self.assertEqual(len(labels), 3)
        for uri in labels:
            self.assertTrue(uri.startswith(netbox_probe.declared_base().replace("127.0.0.1", "localhost") + "/"), uri)

    def test_precedence_cli_then_env_then_compose(self):
        env = {"NETBOX_URL": "http://10.0.0.9:9/"}
        self.assertEqual(netbox_probe.resolve_base("http://a:1", env), "http://a:1")
        self.assertEqual(netbox_probe.resolve_base(None, env), "http://10.0.0.9:9")
        self.assertEqual(netbox_probe.resolve_base(None, {}), "http://127.0.0.1:8082")

    def test_never_reads_another_repository(self):
        with open(netbox_probe.__file__, encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("MANAGER.Docktor", source)
        self.assertNotIn("endpoints.sh\")", source)

    def test_network_hint_silent_when_present_or_no_docker(self):
        present = mock.Mock(return_value=mock.Mock(returncode=0))
        self.assertIsNone(netbox_probe.network_hint(present))
        self.assertIsNone(netbox_probe.network_hint(mock.Mock(side_effect=OSError)))


class ApiContract(unittest.TestCase):
    def setUp(self):
        with open(api_contract.CONTRACT_FILE, encoding="utf-8") as handle:
            self.contract = json.load(handle)

    def test_holds_against_the_shapes_the_plugin_parses(self):
        with stub() as base:
            code, out = run(api_contract.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 0, out)

    def test_a_missing_field_breaks_it(self):
        rows = dict(ROWS, **{"dcim/devices/": {"id": 1, "name": "x"}})
        with stub(rows=rows) as base:
            code, out = run(api_contract.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 2, out)
        self.assertIn("dcim/devices/: a row lacks serial, asset_tag", out)

    def test_holds_with_no_warning_when_every_read_field_is_there(self):
        with stub() as base:
            code, out = run(api_contract.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 0, out)
        self.assertNotIn("⚠️", out)

    def test_an_absent_optional_field_warns_but_holds(self):
        rows = dict(ROWS, **{"dcim/sites/": {"id": 1, "name": "Bench", "slug": "bench"}})
        with stub(rows=rows) as base:
            code, out = run(api_contract.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 0, out)
        self.assertIn("dcim/sites/: a row has no status, device_count, rack_count", out)

    def test_a_major_bump_is_flagged(self):
        with stub(status_doc=dict(STATUS, **{"netbox-version": "5.0.1"})) as base:
            code, out = run(api_contract.main, "--netbox", base, "--token", TOKEN)
        self.assertEqual(code, 2, out)
        self.assertIn("not major 4", out)

    def test_refused_token_is_2_and_no_token_is_2(self):
        with stub() as base:
            self.assertEqual(run(api_contract.main, "--netbox", base, "--token", "bad")[0], 2)
            self.assertEqual(run(api_contract.main, "--netbox", base)[0], 2)

    def test_nothing_answers_is_1(self):
        code, out = run(api_contract.main, "--netbox", "http://127.0.0.1:%d" % closed_port(),
                        "--token", TOKEN, "--timeout", "1")
        self.assertEqual(code, 1, out)


if __name__ == "__main__":
    unittest.main()
