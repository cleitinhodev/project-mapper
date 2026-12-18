"""Static declarations and local dependency hints from optional grammars."""
from functools import lru_cache
from importlib import import_module
from pathlib import PurePosixPath
from collections import defaultdict
import re
import posixpath

SUFFIX = {".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".cs": "csharp"}
SUFFIX.update({".c": "c", ".h": "c", ".cpp": "cpp", ".cxx": "cpp", ".cc": "cpp",
               ".hpp": "cpp", ".hh": "cpp", ".hxx": "cpp", ".rs": "rust", ".go": "go"})
KINDS = set("""
function_definition namespace_definition class_specifier struct_specifier enum_specifier
function_item struct_item enum_item trait_item impl_item type_item const_item type_spec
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
    if node.type == "function_definition":
        part = node.child_by_field_name("declarator")
        while part and part.type not in ("identifier", "field_identifier", "qualified_identifier", "destructor_name"):
            part = part.child_by_field_name("declarator")
        return part
    if node.type == "impl_item":
        return node.child_by_field_name("type")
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
        if kind == "preproc_include":
            part = node.child_by_field_name("path")
            if part and part.type == "string_literal":
                targets.add("include:" + part.text[1:-1].decode())
        if kind == "mod_item" and not node.child_by_field_name("body"):
            part = node.child_by_field_name("name")
            if part:
                targets.add("mod:" + part.text.decode())
        if kind == "import_spec":
            part = node.child_by_field_name("path")
            if part:
                targets.add("go:" + part.text[1:-1].decode())
        if kind in ("package_header", "package_declaration", "namespace_declaration",
                    "file_scoped_namespace_declaration", "using_directive", "import", "import_declaration"):
            match = re.match(r"(package|namespace|using|import)\s+(?:static\s+)?([\w.*]+)", node.text.decode())
            if match:
                prefix = "provides:" if match[1] in ("package", "namespace") else "uses:"
                targets.add(prefix + match[2].removesuffix(".*"))
        if name:
            if lang == "go" and kind == "method_declaration":
                receiver = node.child_by_field_name("receiver")
                if receiver and receiver.named_child_count:
                    typ = receiver.named_child(0).child_by_field_name("type")
                    if typ:
                        scope = (*scope, typ.text.decode().lstrip("*"))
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
    go_dirs = defaultdict(set)
    for file in imports:
        if file.endswith(".go") and not file.endswith("_test.go") and posixpath.dirname(file):
            go_dirs[posixpath.dirname(file)].add(file)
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
            folder = posixpath.dirname(path)
            if target.startswith("include:"):
                choices = [posixpath.normpath(posixpath.join(folder, target[8:])), target[8:]]
                for candidate in choices:
                    if candidate in imports and candidate != path:
                        edges[path].add(candidate)
                        break
            elif target.startswith("mod:"):
                if posixpath.basename(path) not in ("main.rs", "lib.rs", "mod.rs"):
                    folder = path[:-3]
                prefix = posixpath.join(folder, target[4:])
                edges[path].update({prefix + ".rs", prefix + "/mod.rs"}.intersection(imports))
            elif target.startswith("go:"):
                package = target[3:]
                while package:
                    edges[path].update(go_dirs.get(package, set()) - {path})
                    package = package.partition("/")[2]
            elif target.startswith("uses:"):
                edges[path].update(providers[lang, target[5:]] - {path})
