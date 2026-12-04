import json
from threading import Thread
from unittest import TestCase
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import HTTPServer
from review_app_v2 import Handler, fixture

class Surface(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = HTTPServer(("127.0.0.1",0),Handler)
        cls.base = f"http://127.0.0.1:{cls.http.server_port}"
        cls.thread=Thread(target=cls.http.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.thread.join()
        cls.http.server_close()

    def post(self, data):
        r=Request(self.base+"/compare",data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
        with urlopen(r,timeout=3) as resp:
            self.assertEqual(resp.headers["Cache-Control"],"no-store")
            return json.load(resp)

    def test_five_frozen_scenarios(self):
        outcomes={"clean":("matches snapshot",)*3,"wrong-version":("abstain",)*3,
                  "partial":("matches snapshot","matches snapshot","abstain"),"stale":("abstain",)*3,
                  "disagreement":("matches snapshot","hold for review","matches snapshot")}
        for case,want in outcomes.items():
            with self.subTest(case=case):
                rows=self.post(fixture(case))
                self.assertTupleEqual(tuple(item["verdict"] for item in rows.values()),want)
                if case=="disagreement":
                    self.assertEqual([(r["source_id"],r["value"]) for r in rows["recruitment"]["sources"]],
                                     [("fiction-A","recruiting"),("fiction-B","completed")])

    def test_conflict_order_reversal_then_clean(self):
        data = fixture("disagreement")
        for wanted in (["fiction-A", "fiction-B"], ["fiction-B", "fiction-A"]):
            outcome = self.post(data)["recruitment"]
            self.assertEqual(outcome["verdict"], "hold for review")
            self.assertEqual([row["source_id"] for row in outcome["sources"]], wanted)
            self.assertEqual({row["value"] for row in outcome["sources"]}, {"recruiting", "completed"})
            self.assertNotIn("selected", outcome)
            self.assertNotIn("claimed", outcome)
            data["sources"].reverse()
        self.assertEqual(self.post(fixture("clean"))["recruitment"]["verdict"], "matches snapshot")

    def test_page_and_malformed_input(self):
        with urlopen(self.base+"/",timeout=3) as resp:
            page=resp.read().decode()
        for text in ("Old update, recent retrieval","Peer sources disagree","Input changed. Compare again.","serial!==seq","Conflict: review required. No value selected."):
            self.assertIn(text,page)
        req=Request(self.base+"/compare",data=b'{',headers={"Content-Type":"application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(req,timeout=3)
        self.assertEqual(err.exception.code,400)
