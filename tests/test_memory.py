import io
import tempfile
from pathlib import Path
from unittest import TestCase, mock
from project_mapper.memory import notes


class MemoryTests(TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, folder = [Path(tmp) / x for x in ("a", "b", "data")]
            a.mkdir()
            b.mkdir()
            def call(root, action, key=None):
                return notes(root, folder, action, key, 10, 0)[0]
            with mock.patch("sys.stdin", io.StringIO("Reviewed")):
                call(a, "remember", "status")
            self.assertEqual(call(b, "recall"), [])
            self.assertNotIn("value", call(a, "recall")[0])
            self.assertEqual(call(a, "recall", "status")[0]["value"], "Reviewed")
            self.assertTrue(call(a, "forget", "status")[0]["deleted"])
            self.assertEqual(call(a, "recall"), [])
            with self.assertRaises(ValueError):
                notes(a, a, "remember", "x", 1, 0)
