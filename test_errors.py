import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ErrorTest(unittest.TestCase):
    def run_demo(self, text):
        with tempfile.TemporaryDirectory() as folder:
            fixture = Path(folder, "input.json")
            fixture.write_text(text, encoding="utf-8")
            return subprocess.run([sys.executable, "-B", Path(__file__).with_name("demo.py"), fixture],
                                  capture_output=True, text=True, timeout=30)

    def test_missing_field_is_named(self):
        result = self.run_demo("{}")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing required field 'context'", result.stderr)

    def test_missing_context_field_is_named(self):
        example = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))
        for key in ("query", "device", "engine", "observed_on", "surface"):
            context = {name: value for name, value in example["context"].items() if name != key}
            result = self.run_demo(json.dumps({**example, "context": context}))
            self.assertEqual(result.returncode, 2)
            self.assertIn(f"missing required field 'context.{key}'", result.stderr)

    def test_fixture_of_the_wrong_type_is_named(self):
        for text in ("[]", "null", "3", '"text"', "true"):
            with self.subTest(text):
                result = self.run_demo(text)
                self.assertEqual(result.returncode, 2)
                self.assertIn("the fixture must be a JSON object", result.stderr)

    def test_wrong_shape_does_not_print_a_traceback(self):
        result = self.run_demo('{"requested_depth": 1, "context": []}')
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
