"""Static declarations and local dependency hints from optional grammars."""
from functools import lru_cache
from importlib import import_module
from pathlib import PurePosixPath
from collections import defaultdict
import re

SUFFIX = {".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".cs": "csharp"}
KINDS = set("""
class_declaration interface_declaration enum_declaration record_declaration
method_declaration constructor_declaration function_declaration struct_declaration
property_declaration object_declaration delegate_declaration
""".split())


class MissingLanguageParser(Exception):
    pass


@lru_cache(None)
def parser(lang):
    try:
        from tree_sitter import Parser, Language
        module = import_module("tree_sitter_" + ("c_sharp" if lang == "csharp" else lang))
        return Parser(Language(module.language()))
    except (ImportError, TypeError, AttributeError, ValueError, OSError) as exc:
        raise MissingLanguageParser from exc


def identifier(node):
    return node.child_by_field_name("name")


def analyze(lang, source, path):
    tree = parser(lang).parse(source.encode())
    if tree.root_node.has_error:
        raise SyntaxError
    stack = [(tree.root_node, ())]
    symbols, refs, targets = [], set(), set()
    while stack:
        node, scope = stack.pop()
        kind = node.type
        name = identifier(node) if kind in KINDS else None
        if kind in ("package_header", "package_declaration", "namespace_declaration",
                    "file_scoped_namespace_declaration", "using_directive", "import", "import_declaration"):
            match = re.match(r"(package|namespace|using|import)\s+(?:static\s+)?([\w.*]+)", node.text.decode())
            if match:
                prefix = "provides:" if match[1] in ("package", "namespace") else "uses:"
                targets.add(prefix + match[2].removesuffix(".*"))
        if name:
            scope = (*scope, name.text.decode())
            symbols.append(dict(name=".".join(scope), path=path, kind=kind,
                                start=node.start_point.row + 1, end=node.end_point.row + 1))
        if kind in ("identifier", "field_identifier", "type_identifier"):
            refs.add((node.text.decode(), node.start_point.row + 1))
        stack.extend((child, scope) for child in reversed(node.named_children) if child != name)
    return symbols, refs, targets


def connect(imports, edges, symbols):
    names = defaultdict(set)
    for item in symbols:
        names[item["path"]].add(item["name"].split(".")[0])
    providers = defaultdict(set)
    for path, targets in imports.items():
        lang = SUFFIX[PurePosixPath(path).suffix]
        for target in targets:
            if target.startswith("provides:"):
                package = target[9:]
                providers[lang, package].add(path)
                for name in names[path]:
                    providers[lang, package + "." + name].add(path)
    for path, targets in imports.items():
        lang = SUFFIX[PurePosixPath(path).suffix]
        for target in targets:
            if target.startswith("uses:"):
                edges[path].update(providers[lang, target[5:]] - {path})
