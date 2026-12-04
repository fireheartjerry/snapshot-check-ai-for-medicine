from contextlib import closing
import http.client
import json
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from review_app import Handler

class Review(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.before = json.loads(Path(__file__).with_name("demo.json").read_text())

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, body=None):
        with closing(http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)) as conn:
            conn.request(method, path, body)
            response = conn.getresponse()
            return response.status, response.read()

    def test_page_and_fixture(self):
        self.assertIn(b"Fictional claims and snapshot", self.request("GET", "/")[1])
        self.assertEqual(self.before, json.loads(self.request("GET", "/fixture")[1]))

    def test_match_conflict_abstain(self):
        status, raw = self.request("POST", "/audit", json.dumps(self.before))
        self.assertEqual(200, status)
        out = json.loads(raw)
        self.assertEqual(["matches snapshot", "conflict", "abstain"], [v["verdict"] for v in out.values()])

    def test_wrong_pinned_version_and_stale(self):
        for patch in ({"expected_version": "wrong"}, {"as_of": "2026-12-31"}):
            status, raw = self.request("POST", "/audit", json.dumps(self.before | patch))
            self.assertEqual(200, status)
            self.assertTrue(all(v["verdict"] == "abstain" for v in json.loads(raw).values()))

    def test_bad_json_recovers(self):
        self.assertEqual(400, self.request("POST", "/audit", "{")[0])
        self.assertEqual(200, self.request("POST", "/audit", json.dumps(self.before))[0])
