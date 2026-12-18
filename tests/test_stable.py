import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ContractTests(unittest.TestCase):
    def call(self, *args, stdin=""):
        result = subprocess.run([sys.executable, "-m", "project_mapper", *args],
                                text=True, input=stdin, capture_output=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_pipeline(self):
        result = self.call("context", "examples/shop", "pricing total")
        target = result["rows"][0]["at"]
        batch = self.call("batch", "examples/shop", stdin=json.dumps([["read", target], ["summary"]]))
        self.assertIn("round", batch["rows"][0]["rows"][0]["source"])

    def test_memory_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["examples/shop", "rule", "--memory-dir", tmp]
            self.call("remember", *args, stdin="first")
            self.call("remember", *args, stdin="second")
            self.assertEqual(self.call("recall", *args)["rows"][0]["value"], "second")
            self.assertTrue(self.call("forget", *args)["rows"][0]["deleted"])

    def test_cache_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["summary", "examples/shop", "--cache-dir", tmp]
            self.assertEqual(self.call(*args)["cache"]["misses"], 3)
            self.assertEqual(self.call(*args)["cache"]["hits"], 3)
