import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from project_mapper.cli import main

SHOP = Path(__file__).resolve().parents[1] / "examples/shop"


class MapperTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def put(self, path, src):
        file = self.root / path
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_text(src, encoding="utf-8")

    def call(self, cmd, *args, root=None, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = main([cmd, str(root or self.root), *args])
        self.assertEqual(status, code, out.getvalue())
        return json.loads(out.getvalue())

    def test_summary(self):
        row = self.call("summary", root=SHOP)["rows"][0]
        self.assertEqual((row["files"], row["symbols"], row["edges"]), (3, 5, 2))

    def test_impact(self):
        self.assertEqual(self.call("impact", "pricing.py", root=SHOP)["rows"],
                         [dict(path="cart.py", distance=1), dict(path="app.py", distance=2)])

    def test_decorated_method(self):
        self.put("m.py", "class C:\n    @staticmethod\n    async def café():\n        pass")
        row = self.call("read", "m.py:C.café")["rows"][0]
        self.assertEqual((row["start"], row["end"]), (2, 4))
        self.assertTrue(row["source"].lstrip().startswith("@"))

    def test_ambiguous(self):
        for path in ("a.py", "b.py"):
            self.put(path, "x: int = 2")
        self.assertEqual(self.call("read", "x", code=1)["error"], "ambiguous_symbol")
        self.assertEqual(self.call("read", "b.py:x")["rows"][0]["source"], "x: int = 2")

    def test_no_arbitrary_reads(self):
        self.assertEqual(self.call("read", "../private.py:x", code=1)["error"], "symbol_not_found")

    def test_cycle(self):
        self.put("src/pkg/a.py", "from . import b")
        self.put("src/pkg/b.py", "from pkg.a import C")
        self.assertEqual(self.call("impact", "src/pkg/a.py")["total"], 1)
        self.assertEqual(self.call("deps")["rows"][1]["imports"], ["src/pkg/a.py"])

    def test_refs(self):
        self.assertEqual(self.call("refs", "total", root=SHOP)["total"], 2)

    def test_no_execution(self):
        marker = self.root / "marker"
        self.put("m.py", f"open({str(marker)!r}, 'w').close()\nx = 1")
        self.assertEqual(self.call("stats")["rows"][0]["symbols"], 1)
        self.assertFalse(marker.exists())

    def test_filters(self):
        for path in (".cache/a.py", "venv/x.py", "secrets.py", "build/y.py", ".env.py"):
            self.put(path, "secret = 42")
        self.assertEqual(self.call("tree")["total"], 0)

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_ignore_subdirectory(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.put(".gitignore", "private*.py\n")
        self.put("app/private2.py", "x=1")
        self.put("app/public.py", "x=2")
        self.assertEqual(self.call("tree", root=self.root / "app")["rows"], ["public.py"])

    def test_link(self):
        self.put("file.txt", "x = 42")
        try:
            (self.root / "link.py").symlink_to(self.root / "file.txt")
        except OSError:
            self.skipTest("symlink unavailable")
        self.assertEqual(self.call("tree")["total"], 0)

    def test_warnings(self):
        self.put("bad.py", "def private_value(")
        self.put("big.py", "#" * 2_000_001)
        result = self.call("scan")
        self.assertEqual(len(result["warnings"]), 2)
        self.assertNotIn("private_value", str(result))

    def test_pagination(self):
        first = self.call("scan", "--limit", "2", root=SHOP)
        self.assertEqual(first["next_offset"], 2)
        self.assertEqual(self.call("scan", "--offset", "2", root=SHOP)["rows"],
                         self.call("scan", root=SHOP)["rows"][2:])

    def test_diff(self):
        self.put("before/a.py", "x=1")
        self.put("after/a.py", "y=1")
        rows = self.call("diff", str(self.root / "after"), root=self.root / "before")["rows"]
        self.assertEqual([r["change"] for r in rows], ["removed", "added"])

    def test_find(self):
        self.assertEqual(self.call("find", "CHECK", root=SHOP)["rows"][0]["name"], "Cart.checkout")

    def test_invalid_input(self):
        self.assertEqual(self.call("find", code=1)["error"], "invalid_query")
        self.assertEqual(self.call("tree", "--limit", "0", code=1)["error"], "invalid_page")
