"""Optional syntax trees for JavaScript, JSX, TypeScript and TSX."""
from functools import lru_cache
import posixpath

EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs")
KINDS = {
    "function_declaration": "function", "generator_function_declaration": "function",
    "class_declaration": "class", "abstract_class_declaration": "class",
    "interface_declaration": "interface", "type_alias_declaration": "type",
    "enum_declaration": "enum", "method_definition": "method",
    "variable_declarator": "variable",
}


class MissingWebParser(Exception):
    pass


@lru_cache(maxsize=3)
def parser(kind):
    try:
        from tree_sitter import Language, Parser
        import tree_sitter_javascript as js
        import tree_sitter_typescript as ts
        grammar = {"js": js.language, "ts": ts.language_typescript, "tsx": ts.language_tsx}
        return Parser(Language(grammar[kind]()))
    except (ImportError, AttributeError, TypeError, ValueError, OSError) as exc:
        raise MissingWebParser from exc


def resolve(path, spec, files):
    """Match relative paths against indexed keys only. Never open import paths."""
    if not spec.startswith(("./", "../")):
        return None
    base = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
    stem, ext = posixpath.splitext(base)
    options = [base]
    for suffix in {".js": (".ts", ".tsx"), ".jsx": (".tsx",),
                   ".mjs": (".mts",), ".cjs": (".cts",)}.get(ext, ()):
        options.append(stem + suffix)
    for prefix in (base, base + "/index"):
        options.extend(prefix + suffix for suffix in EXTENSIONS)
    return next((p for p in options if p.endswith(EXTENSIONS) and p in files), None)


def import_string(node):
    if node.type in ("export_statement", "import_statement"):
        return node.child_by_field_name("source")
    if node.type == "call_expression":
        fn = node.child_by_field_name("function")
        args = node.child_by_field_name("arguments")
        if fn and fn.text in (b"require", b"import") and args and args.named_child_count:
            return args.named_child(0)
    return None


def analyze(path, source):
    language = "tsx" if path.endswith(".tsx") else "ts" if path.endswith((".ts", ".cts", ".mts")) else "js"
    root = parser(language).parse(source.encode()).root_node
    if root.has_error:
        raise SyntaxError
    symbols, refs, imports = [], set(), set()
    stack = [(root, ())]
    while stack:
        node, scope = stack.pop()
        spec = import_string(node)
        if spec and spec.type == "string":
            imports.add(spec.text[1:-1].decode())
        kind = KINDS.get(node.type)
        name = node.child_by_field_name("name") if kind else None
        if name and name.type in ("identifier", "property_identifier", "type_identifier", "private_property_identifier"):
            value = node.child_by_field_name("value")
            if kind == "variable" and value and value.type in ("arrow_function", "function_expression", "generator_function"):
                kind = "function"
            label = name.text.decode()
            span = node
            if node.type == "variable_declarator":
                span = node.parent
            if span.parent and span.parent.type == "export_statement":
                span = span.parent
            if kind != "variable" or not scope:
                symbols.append(dict(path=path, name=".".join((*scope, label)), kind=kind,
                                    start=span.start_point.row + 1, end=span.end_point.row + 1))
            if kind != "variable":
                scope = (*scope, label)
        if node.type in ("identifier", "property_identifier", "type_identifier",
                         "shorthand_property_identifier", "private_property_identifier"):
            refs.add((node.text.decode(), node.start_point.row + 1))
        stack.extend((child, scope) for child in reversed(node.named_children) if child != name)
    return symbols, refs, imports
