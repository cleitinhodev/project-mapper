from pathlib import Path
import io
import contextlib
import json
import unittest
from project_mapper.cli import main


class ContextTests(unittest.TestCase):
    def run_query(self, budget):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["context", str(Path(__file__).resolve().parents[1] / "examples/shop"),
                  "cart", "--max-bytes", str(budget)])
        return json.loads(out.getvalue())

    def test_budget(self):
        result = self.run_query(60)
        self.assertEqual(result["next_offset"], 1)
        self.assertEqual(result["rows"][0]["at"], "cart.py:Cart")
        self.assertLessEqual(len(json.dumps(result["rows"])), 60)
        self.assertEqual(self.run_query(2)["error"], "budget_too_small")
