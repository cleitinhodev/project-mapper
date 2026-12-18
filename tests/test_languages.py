from pathlib import Path
import tempfile
import unittest
from project_mapper import languages
from project_mapper.cli import Index


class LanguageTests(unittest.TestCase):
    def check(self, filename, source, name, consumer, use):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for file, text in [(filename, source), (consumer, use)]:
                path = root / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text + "\n", encoding="utf8")
            lang = languages.SUFFIX[Path(filename).suffix]
            try:
                languages.parser(lang)
            except languages.MissingLanguageParser:
                self.skipTest("Install requirements-languages.txt")
            index = Index(root, lang)
            self.assertFalse(index.warnings, index.warnings)
            self.assertTrue(index.query("read", name)[0]["source"])
            self.assertTrue(index.query("refs", name.split(".")[-1]))
            self.assertIn(filename, index.edges[consumer])

    def test_java(self):
        self.check("Cart.java", "package shop; class Cart { int pay(){return 1;} }", "Cart.pay",
                   "Use.java", "import shop.Cart; class Use { int f(Cart c){return c.pay();} }")

    def test_csharp(self):
        self.check("Cart.cs", "namespace Shop; class Cart { public int Pay()=>1; }", "Cart.Pay",
                   "Use.cs", "using Shop; class Use { int F(Cart c)=>c.Pay(); }")

    def test_kotlin(self):
        self.check("Cart.kt", "package shop\nclass Cart {\n fun pay():Int = 2\n}", "Cart.pay",
                   "Use.kt", "import shop.Cart\nfun f() = Cart().pay()")

    def test_c(self):
        self.check("cost.h", "static int cost(void){return 2;}", "cost", "main.c",
                   '#include "cost.h"\nint main(){return cost();}')

    def test_cpp(self):
        self.check("cart.hpp", "class Cart {public: int pay(){return 1;} };", "Cart.pay",
                   "use.cpp", '#include "cart.hpp"\nint f(Cart c){return c.pay();}')

    def test_rust(self):
        self.check("cart.rs", "pub fn cost() -> i32 {2}", "cost",
                   "main.rs", "mod cart; fn main(){cart::cost();}")

    def test_go(self):
        self.check("shop/cart.go", "package shop\nfunc Cost() int {return 2}", "Cost",
                   "main.go", 'package main\nimport "demo/shop"\nfunc main(){shop.Cost()}')
