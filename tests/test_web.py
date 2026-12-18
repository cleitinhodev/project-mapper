import io
from pathlib import Path
import unittest
from unittest.mock import patch

from project_mapper import web
from project_mapper.cli import Index, batch

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "examples/web"


class CoreTests(unittest.TestCase):
    def test_missing_parser(self):
        with patch.object(web, "parser", side_effect=web.MissingWebParser):
            index = Index(WEB)
            self.assertEqual(len(index.warnings), 4)
            self.assertEqual(index.warnings[0]["reason"], "MissingWebParser")
            self.assertEqual(Index(WEB, "python").warnings, [])

    def test_batch(self):
        index = Index(ROOT / "examples/shop")
        items = batch(index, io.StringIO('[["scan"],["read","unknown"],["find","cart"]]'), 1, 0)
        self.assertEqual(items[0]["next_offset"], 1)
        self.assertEqual(items[1]["error"], "symbol_not_found")
        self.assertEqual(items[2]["total"], 2)

    def test_bad_batch(self):
        for request in ('[]', '[["diff",".."]]', '[["batch"]]', '[["read"]]', '{}'):
            with self.assertRaises(ValueError):
                batch(None, io.StringIO(request), 1, 0)


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            web.parser("js")
        except web.MissingWebParser:
            raise unittest.SkipTest("Install requirements-web.txt for web tests")
        cls.index = Index(WEB, "web")

    def test_mixed_impact(self):
        self.assertEqual(self.index.warnings, [])
        rows = self.index.query("impact", "pricing.ts")
        self.assertEqual([r["path"] for r in rows], ["Cart.tsx", "index.js", "App.jsx"])

    def test_multiline(self):
        row = self.index.query("read", "pricing.ts:total")[0]
        self.assertEqual((row["start"], row["end"]), (5, 6))
        self.assertTrue(row["source"].startswith("export const"))

    def test_refs(self):
        self.assertEqual([r["line"] for r in self.index.query("refs", "total")], [1, 4])

    def test_class(self):
        rows, refs, imports = web.analyze("m.ts", """
        // function pretend() {}
        export class Café {
          async buy() { return "}"; }
        }
        export type Size = "small" | "large";
        enum Color { Blue }
        """)
        self.assertEqual([r["name"] for r in rows], ["Café", "Café.buy", "Size", "Color"])

    def test_syntax(self):
        with self.assertRaises(SyntaxError):
            web.analyze("broken.jsx", "function broken( {")

    def test_imports(self):
        _, _, imports = web.analyze("a.cjs", """
        const x = require('./lib');
        import("./later.mjs");
        import(variable);
        """)
        self.assertEqual(imports, {"./lib", "./later.mjs"})
        files = {"lib/index.cts", "later.mts", "outside.py"}
        self.assertEqual(web.resolve("a.cjs", "./lib", files), "lib/index.cts")
        self.assertEqual(web.resolve("a.cjs", "./later.mjs", files), "later.mts")
        self.assertIsNone(web.resolve("a.cjs", "./outside.py", files))
        self.assertIsNone(web.resolve("a.cjs", "lib", files))

    def test_filters(self):
        root = ROOT / "examples"
        self.assertEqual(len(Index(root).sources), 7)
        self.assertEqual(len(Index(root, "web").sources), 4)
        self.assertEqual(len(Index(root, "python").sources), 3)
