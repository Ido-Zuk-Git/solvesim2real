"""tools/check_ownership.py on records that are broken or hold something else than expected."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import check_ownership as O


class Ownership(unittest.TestCase):
    P = "registry/progress/b/c.json"

    def record(self, *runs, **fields):
        return json.dumps({"benchmark": "b", "case": "c", **fields, "runs": list(runs)})

    def test_a_record_made_unreadable_counts_as_removed_runs(self):
        base = {self.P: self.record({"id": "r1", "contributor": "alice"})}
        for broken in ("{", "[]"):
            self.assertEqual(O.runs_of(broken), {})
            self.assertEqual(O.top_fields(broken), {})
            self.assertIn("removes run r1 of b/c (contributor @alice)", O.problems(base, {self.P: broken}, [self.P], "bob"))

    def test_a_finding_that_is_no_object(self):
        """The registry's schema refuses it; here it must neither stop the check nor hide the finding after it."""
        run = {"id": "r1", "contributor": "bob", "findings": ["x", {"id": "f", "contributor": "eve"}]}
        (problem,) = O.problems({self.P: None}, {self.P: self.record(run)}, [self.P], "bob")
        self.assertIn("finding f: contributor must be the author of this pull request (@bob), not @eve", problem)

    def test_more_than_one_record(self):
        q = "registry/progress/b/d.json"
        base = {self.P: self.record(), q: self.record()}
        head = {self.P: self.record(notes="x"), q: self.record(notes="y")}
        self.assertEqual(
            O.scope_problems(base, head, [self.P, q], "bob"), ["changes 2 progress records: send one pull request per case"]
        )


if __name__ == "__main__":
    unittest.main()
