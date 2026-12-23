import copy
import json
import unittest
from pathlib import Path

from demo import evaluate

HERE = Path(__file__).parent
BASE = json.loads((HERE / "example.json").read_text(encoding="utf-8"))


def fixture():
    return copy.deepcopy(BASE)


def capture(data, cell):
    return next(row for row in data["observations"] if row["cell"] == cell)


def cells(result):
    return {row["cell"]: (row["status"], row["reason"]) for row in result["cells"]}


class HoldReasons(unittest.TestCase):
    def test_each_cell_has_its_own_status_and_reason(self):
        self.assertEqual(cells(evaluate(fixture())), {
            "north": ("ranked", "observed_within_requested_depth"),
            "east": ("verified_absent", "complete_requested_depth"),
            "south": ("unknown", "incomplete_requested_depth"),
            "west": ("unknown", "missing_capture"),
            "central": ("unknown", "context_mismatch"),
        })

    def test_three_holds_are_distinct(self):
        got = cells(evaluate(fixture()))
        reasons = {got[c][1] for c in ("south", "west", "central")}
        self.assertEqual(len(reasons), 3)

    def test_partial_full_depth_capture_is_not_absent(self):
        data = fixture()
        capture(data, "east")["complete"] = False
        self.assertEqual(cells(evaluate(data))["east"], ("unknown", "incomplete_requested_depth"))

    def test_short_capture_marked_complete_is_not_absent(self):
        data = fixture()
        capture(data, "east")["observed_depth"] = 5
        self.assertEqual(cells(evaluate(data))["east"], ("unknown", "incomplete_requested_depth"))

    def test_dropped_capture_is_missing_not_absent(self):
        data = fixture()
        data["observations"].remove(capture(data, "north"))
        self.assertEqual(cells(evaluate(data))["north"], ("unknown", "missing_capture"))

    def test_map_result_never_counts_as_organic_rank(self):
        data = fixture()
        capture(data, "north")["surface"] = "map"
        self.assertEqual(cells(evaluate(data))["north"], ("unknown", "context_mismatch"))
        data = fixture()
        capture(data, "central")["surface"] = "organic"
        self.assertEqual(cells(evaluate(data))["central"][0], "ranked")

    def test_rank_beyond_requested_depth_is_absent_not_ranked(self):
        data = fixture()
        capture(data, "north").update(rank=11, observed_depth=20)
        self.assertEqual(cells(evaluate(data))["north"], ("verified_absent", "complete_requested_depth"))

    def test_duplicate_and_out_of_grid_captures(self):
        data = fixture()
        data["observations"].append(dict(capture(data, "north")))
        data["observations"].append(dict(capture(data, "north"), cell="far"))
        result = evaluate(data)
        self.assertEqual(cells(result)["north"], ("unknown", "ambiguous_capture"))
        self.assertEqual(result["out_of_grid"], ["far"])
        self.assertEqual(result["denominator"], 5)


class InvalidInput(unittest.TestCase):
    def test_bad_rows_hold(self):
        for change, reason in [({"rank": 0}, "invalid_rank"), ({"rank": True}, "invalid_rank"),
                               ({"rank": "4"}, "invalid_rank"), ({"rank": 12}, "invalid_rank"),
                               ({"observed_depth": 0}, "missing_or_invalid_depth")]:
            data = fixture()
            capture(data, "north").update(change)
            self.assertEqual(cells(evaluate(data))["north"], ("unknown", reason), change)

    def test_bad_inputs_are_rejected(self):
        for change in [lambda d: d.update(requested_depth=0), lambda d: d.update(requested_depth=True),
                       lambda d: d["context"].pop("surface"),
                       lambda d: d["context"].update(observed_on="12/04/2026"),
                       lambda d: d["cells"].append("north"), lambda d: d["cells"].append("")]:
            data = fixture()
            change(data)
            with self.assertRaises(ValueError):
                evaluate(data)

    def test_context_of_the_wrong_type_is_named(self):
        for value in (None, [], "query", 5):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "'context' must be an object"):
                evaluate(dict(fixture(), context=value))


class Walkthrough(unittest.TestCase):
    def test_hand_written_grid_matches_program(self):
        text = (HERE / "WALKTHROUGH.md").read_text(encoding="utf-8")
        grid = text.split("## The grid", 1)[1].split("##", 1)[0]
        rows = [line.split("|")[1:4] for line in grid.splitlines() if line.startswith("| ") and not line.startswith("| ---")]
        written = {c.strip(): (s.strip(), r.strip()) for c, s, r in rows[1:]}
        self.assertEqual(written, cells(evaluate(fixture())))
        self.assertIn("5 planned cells", text)
        self.assertIn("1 of 5 ranked, 1 of 5 verified absent, 3 of 5 unknown", text)


if __name__ == "__main__":
    unittest.main()
