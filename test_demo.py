import json
import unittest
from pathlib import Path

from demo import evaluate


class DemoTest(unittest.TestCase):
    def test_original_cases_and_negative_control(self):
        data = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))
        result = evaluate(data)
        assert result["counts"] == {"ranked": 1, "verified_absent": 1, "unknown": 3}
        assert result["denominator"] == 5
        assert result["cells"][-1]["reason"] == "context_mismatch"
        data["observations"].append(data["observations"][0])
        assert evaluate(data)["cells"][0]["reason"] == "ambiguous_capture"
