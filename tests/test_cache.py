import tempfile
import unittest
from pathlib import Path
from project_mapper.cli import Index


class CacheTests(unittest.TestCase):
    def test_reuse_edit_drop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "src"
            root.mkdir()
            cache = Path(tmp) / "data"
            (root / "a.py").write_text('import b\nx="SENSITIVE_BODY"')
            b = root / "b.py"
            b.write_text("Y=1")
            def index():
                return Index(root, cache_dir=cache)
            self.assertEqual(index().cache_stats["misses"], 2)
            self.assertEqual(index().cache_stats["hits"], 2)
            b.write_text("Z=1")
            self.assertEqual(index().cache_stats, dict(hits=1, misses=1))
            self.assertEqual(index().query("read", "Z")[0]["source"], "Z=1")
            b.unlink()
            self.assertFalse(index().edges["a.py"])
            self.assertNotIn(b"SENSITIVE_BODY", next(cache.glob("*.sqlite3")).read_bytes())
            with self.assertRaises(ValueError):
                Index(root, cache_dir=root)
