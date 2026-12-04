import unittest
from audit import audit
from copy import deepcopy

BASE = {"id":"FIC-42", "version":"3", "captured":"2026-11-10",
        "fields":{"first_posted":"2026-11-07","recruitment":"Recruiting","sites":["North Hall","West Centre"]}}
CLAIM = {"id":"FIC-42","first_posted":"2026-11-07","recruitment":"OPEN TO RECRUITMENT","sites":["West Centre","North  Hall"]}
NOW = "2026-11-16"

class AuditTests(unittest.TestCase):
    def test_normalization_and_provenance(self):
        got = audit(CLAIM, BASE, NOW)
        self.assertEqual({v["verdict"] for v in got.values()}, {"matches snapshot"})
        self.assertEqual(got["sites"]["provenance"]["version"], "3")
    def test_real_conflicts(self):
        got = audit({**CLAIM,"recruitment":"completed","sites":["East Hall"]}, BASE, NOW)
        self.assertEqual(got["recruitment"]["verdict"],"conflict")
        self.assertEqual(got["sites"]["verdict"],"conflict")
    def test_missing_fields(self):
        b = deepcopy(BASE)
        del b["fields"]["first_posted"]
        self.assertEqual(audit(CLAIM,b,NOW)["first_posted"]["verdict"],"abstain")
    def test_stale_or_future_snapshot_never_reassures(self):
        for now in ("2026-12-11", "2026-11-01"):
            self.assertEqual({v["verdict"] for v in audit(CLAIM,BASE,now).values()}, {"abstain"})
    def test_wrong_id_never_reassures(self):
        self.assertEqual(audit({**CLAIM,"id":"FIC-43"},BASE,NOW)["sites"]["verdict"],"abstain")
    def test_unknown_status_or_bad_date(self):
        got = audit({**CLAIM,"recruitment":"likely enrolling","first_posted":"immediately"},BASE,NOW)
        self.assertEqual(got["recruitment"]["verdict"],"abstain")
        self.assertEqual(got["first_posted"]["verdict"],"abstain")
