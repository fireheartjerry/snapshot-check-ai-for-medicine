from copy import deepcopy
from unittest import TestCase
from source_review import compare_sources

class SourceReview(TestCase):
    def setUp(self):
        fields = {"first_posted": "2026-10-01", "recruitment": "recruiting", "sites": ["Fictional Lab"]}
        self.input = {"review_at": "2026-11-20T12:00:00Z", "expected_version": "v3",
                      "summary": {"id":"fiction-03", **deepcopy(fields)},
                      "sources": [{"source_id":"fiction-A","id":"fiction-03","version":"v3",
                                   "updated_at":"2026-11-20T10:00:00Z","retrieved_at":"2026-11-20T11:59:00Z","fields":fields}]}

    def verdicts(self):
        return [x["verdict"] for x in compare_sources(self.input).values()]

    def test_clean(self):
        self.assertEqual(self.verdicts(), ["matches snapshot"] * 3)

    def test_wrong_version(self):
        self.input["sources"][0]["version"] = "v2"
        self.assertEqual(self.verdicts(), ["abstain"] * 3)

    def test_partial(self):
        self.input["sources"][0]["fields"].pop("sites")
        self.assertEqual(self.verdicts(), ["matches snapshot", "matches snapshot", "abstain"])

    def test_stale(self):
        self.input["sources"][0]["updated_at"] = "2026-11-18T12:00:00Z"
        self.assertEqual(self.verdicts(), ["abstain"] * 3)

    def test_conflict_keeps_values_and_sources(self):
        other = deepcopy(self.input["sources"][0])
        other["source_id"] = "fiction-B"
        other["fields"]["recruitment"] = "completed"
        self.input["sources"].append(other)
        decision = compare_sources(self.input)["recruitment"]
        self.assertEqual(decision["verdict"], "hold for review")
        self.assertEqual([(x["source_id"],x["value"]) for x in decision["sources"]],
                         [("fiction-A","recruiting"),("fiction-B","completed")])

    def test_exact_boundary_then_expired(self):
        self.input["sources"][0]["updated_at"] = "2026-11-19T07:00:00-05:00"
        self.assertEqual(self.verdicts(), ["matches snapshot"] * 3)
        self.input["sources"][0]["updated_at"] = "2026-11-19T06:59:59-05:00"
        self.assertEqual(self.verdicts(), ["abstain"] * 3)

    def test_duplicate_not_independent(self):
        self.input["sources"].append(deepcopy(self.input["sources"][0]))
        self.assertEqual(self.verdicts(), ["abstain"] * 3)

    def test_future_and_naive_are_unusable(self):
        for ts in ("2026-11-20T12:00:01Z","2026-11-20T10:00:00"):
            self.input["sources"][0]["updated_at"] = ts
            self.assertEqual(self.verdicts(), ["abstain"] * 3)
