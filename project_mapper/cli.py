"""Read-only multi-language source index. Never import target modules."""
import argparse
import ast
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import sqlite3
from .cache import Cache
from .memory import notes
import tokenize
from collections import defaultdict

from . import __version__, web, languages

SKIP = {"venv", "env", "__pycache__", "node_modules", "build", "dist",
        "site-packages", "vendor", "secrets", "credentials", "local_settings"}
MAX_FILE = 2_000_000
COMMANDS = "scan tree find read refs deps impact summary stats diff batch context".split()


def candidates(root, warnings):
    paths = []
    def error(_):
        warnings.append({"reason": "unreadable_directory"})

    for base, dirs, names in os.walk(root, onerror=error):
        folder = Path(base)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")
                         and d.lower() not in SKIP and not (folder / d).is_symlink()
                         and not getattr(os.path, "isjunction", lambda path: False)(folder / d)
                         and not (folder / d / ".git").exists())
        for name in sorted(names):
            path = folder / name
            if (name.endswith((".py", *web.EXTENSIONS, *languages.SUFFIX)) and not name.startswith(".")
                    and path.stem.lower() not in SKIP and not path.is_symlink()
                    and path.is_file() and path.resolve().is_relative_to(root.resolve())):
                paths.append(path.relative_to(root).as_posix())
    for d in (root, *root.parents):
        if (d / ".git").exists():
            break
        if os.path.ismount(d):
            return sorted(paths)
    else:
        return sorted(paths)
    if paths:
        # Ignore the index so even tracked files matching ignore rules are omitted.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        proc = subprocess.run(
            ["git", "-c", "core.fsmonitor=false", "check-ignore", "--no-index", "-z", "--stdin"],
            input=os.fsencode("\0".join(paths) + "\0"), cwd=root, env=env,
            capture_output=True, timeout=30)
        if proc.returncode not in (0, 1):
            raise ValueError("git_ignore_failed")
        ignored = set(os.fsdecode(proc.stdout).split("\0"))
        paths = [p for p in paths if p not in ignored]
    return sorted(paths)


class Visitor(ast.NodeVisitor):
    def __init__(self, path, package):
        self.path = path
        self.package = package
        self.scope = []
        self.symbols = []
        self.refs = set()
        self.imports = set()

    def define(self, node, kind, name):
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        self.symbols.append(dict(path=self.path, name=".".join(self.scope + [name]),
                                 kind=kind, start=start, end=node.end_lineno))

    def visit_ClassDef(self, node):
        self.define(node, type(node).__name__, node.name)
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.refs.add((node.id, node.lineno))

    def visit_Attribute(self, node):
        if isinstance(node.ctx, ast.Load):
            self.refs.add((node.attr, node.lineno))
        self.generic_visit(node)

    def visit_Assign(self, node):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            if isinstance(target, ast.Name) and not self.scope:
                self.define(node, "variable", target.id)
        self.generic_visit(node)

    visit_AnnAssign = visit_Assign

    def visit_Import(self, node):
        for item in node.names:
            self.imports.add(item.name)

    def visit_ImportFrom(self, node):
        prefix = []
        if node.level:
            if node.level > len(self.package):
                return
            prefix = self.package[:len(self.package) + 1 - node.level]
        if node.module:
            prefix.append(node.module)
        for item in node.names:
            self.imports.add(".".join(prefix + [item.name]))
            self.refs.add((item.name, node.lineno))


def parse_file(name, source, language):
    if language == "python":
        visit = Visitor(name, name[:-3].split("/")[:-1])
        visit.visit(ast.parse(source))
        return visit.symbols, visit.refs, visit.imports
    if language == "web":
        return web.analyze(name, source)
    return languages.analyze(language, source, name)


def file_language(name):
    return languages.SUFFIX.get(Path(name).suffix, "python" if name.endswith(".py") else "web")


class Index:
    def __init__(self, root, language="all", cache_dir=None):
        self.warnings = []
        self.symbols = []
        self.refs = defaultdict(list)
        self.edges = defaultdict(set)
        self.sources = {}
        self.cache_stats = None
        if not root.is_dir():
            raise ValueError("invalid_root")
        cache = Cache(cache_dir, root, language) if cache_dir else None
        try:
            self.build(root, language, cache)
            if cache:
                self.cache_stats = cache.finish()
        finally:
            if cache:
                cache.db.close()

    def build(self, root, language, cache):
        web_imports = {}
        extra_imports = {}
        modules = defaultdict(set)
        imports = {}
        for name in candidates(root, self.warnings):
            lang = file_language(name)
            if language not in ("all", lang):
                continue
            try:
                with (root / name).open("rb") as stream:
                    data = stream.read(MAX_FILE + 1)
                if len(data) > MAX_FILE:
                    self.warnings.append(dict(path=name, reason="too_large"))
                    continue
                encoding = "utf-8-sig"
                if lang == "python":
                    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
                source = data.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
                def parse():
                    return parse_file(name, source, lang)
                symbols, refs, targets = cache.load(name, data, parse) if cache else parse()
            except (languages.MissingLanguageParser, web.MissingWebParser, SyntaxError, UnicodeError, LookupError, OSError, RecursionError, ValueError) as exc:
                self.warnings.append(dict(path=name, reason=type(exc).__name__))
                continue
            self.sources[name] = source
            self.symbols.extend(symbols)
            for token, line in sorted(refs):
                self.refs[token].append(dict(path=name, line=line))
            if lang == "python":
                parts = name[:-3].split("/")
                module = parts[:-1] if parts[-1] == "__init__" else parts
                modules[".".join(module)].add(name)
                if module[:1] == ["src"]:
                    modules[".".join(module[1:])].add(name)
                imports[name] = targets
            elif lang == "web":
                web_imports[name] = targets
            else:
                extra_imports[name] = targets
        languages.connect(extra_imports, self.edges, self.symbols)
        for name, targets in web_imports.items():
            for spec in sorted(targets):
                dep = web.resolve(name, spec, self.sources)
                if dep and dep != name:
                    self.edges[name].add(dep)
        for name, targets in imports.items():
            for target in targets:
                while target:
                    if target in modules:
                        self.edges[name].update(modules[target] - {name})
                        break
                    target = target.rpartition(".")[0]

    def context(self, query):
        """Rank matches by symbol and path without copying source into output."""
        terms = query.casefold().split()
        if not terms:
            raise ValueError("invalid_query")
        ranked = []
        for symbol in self.symbols:
            name = symbol["name"].casefold()
            path = symbol["path"].casefold()
            if not all(term in name or term in path for term in terms):
                continue
            score = sum(8 if name.split(".")[-1] == t else 4 if t in name else 1 for t in terms)
            ranked.append((-score, symbol["path"], symbol["start"], symbol["name"], symbol["end"]))
        return [dict(at=f"{path}:{name}", lines=[start, end])
                for _, path, start, name, end in sorted(ranked)]

    def query(self, cmd, q):
        if cmd == "tree":
            return list(self.sources)
        if cmd == "scan":
            return self.symbols
        if cmd in ("stats", "summary"):
            info = dict(files=len(self.sources), symbols=len(self.symbols),
                        lines=sum(len(s.splitlines()) for s in self.sources.values()),
                        edges=sum(map(len, self.edges.values())))
            if cmd == "summary":
                info["modules"] = list(self.sources)[:10]
            return [info]
        if cmd == "context":
            return self.context(q)
        if cmd == "find":
            return [s for s in self.symbols if q.casefold() in s["name"].casefold()]
        if cmd == "refs":
            return self.refs[q]
        if cmd == "deps":
            return [dict(path=p, imports=sorted(self.edges[p])) for p in self.sources]
        if cmd == "impact":
            if q not in self.sources:
                raise ValueError("file_not_indexed")
            reverse = defaultdict(set)
            for path, deps in self.edges.items():
                for dep in deps:
                    reverse[dep].add(path)
            seen, frontier, rows, depth = {q}, {q}, [], 0
            while frontier:
                depth += 1
                frontier = {p for dep in frontier for p in reverse[dep]} - seen
                seen.update(frontier)
                rows.extend(dict(path=p, distance=depth) for p in sorted(frontier))
            return rows
        path, _, name = q.rpartition(":")
        found = [s for s in self.symbols if s["name"] == name and (not path or s["path"] == path)]
        if len(found) != 1:
            raise ValueError("ambiguous_symbol" if found else "symbol_not_found")
        s = found[0]
        lines = self.sources[s["path"]].split("\n")
        return [dict(s, source="\n".join(lines[s["start"] - 1:s["end"]]))]


def compare(before, after):
    def keys(index):
        return {(s["path"], s["name"], s["kind"]) for s in index.symbols}
    a, b = keys(before), keys(after)
    return [dict(change=op, path=p, name=n, kind=k)
            for op, items in (("removed", a-b), ("added", b-a))
            for p, n, k in sorted(items)]


def batch(index, stream, limit, offset):
    """One JSON array of queries, one index, independent per-query errors."""
    requests = json.load(stream)
    if not isinstance(requests, list) or not 1 <= len(requests) <= 32:
        raise ValueError("invalid_batch")
    results = []
    for item in requests:
        if (not isinstance(item, list) or not 1 <= len(item) <= 2
                or not all(isinstance(arg, str) and arg for arg in item)
                or item[0] not in COMMANDS or item[0] in ("batch", "diff")
                or (len(item) == 2) != (item[0] in ("context", "find", "read", "refs", "impact"))):
            raise ValueError("invalid_batch")
        row = dict(command=item[0], rows=[])
        try:
            rows = index.query(item[0], item[1] if len(item) == 2 else None)
            end = offset + limit
            row.update(rows=rows[offset:end], total=len(rows), next_offset=end if end < len(rows) else None)
        except ValueError as exc:
            row["error"] = str(exc)
        results.append(row)
    return results


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["serve"]:
        from .server import serve
        return serve(argv[1:])
    parser = argparse.ArgumentParser(prog="pmap-ai", description=__doc__,
                                     epilog="Optional MCP server: serve ROOT")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", choices=COMMANDS + ["remember", "recall", "forget"])
    parser.add_argument("--memory-dir", type=Path)
    parser.add_argument("root", type=Path, help="project directory")
    parser.add_argument("query", nargs="?", help="name, path:qualified.name, path or second root")
    parser.add_argument("--language", choices=["all", "python", "web", *sorted(set(languages.SUFFIX.values()))], default="all")
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--max-bytes", type=int, help="context rows JSON budget")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--format", choices=["json", "text"], default="json")
    args = parser.parse_args(argv)
    cmd, q = args.command, args.query
    result = dict(schema=1, version=__version__, command=cmd, rows=[], warnings=[])
    try:
        if not 0 < args.limit <= 1000000 or not 0 <= args.offset < 2**63:
            raise ValueError("invalid_page")
        if cmd in ("remember", "recall", "forget"):
            rows, total = notes(args.root.resolve(), args.memory_dir, cmd, q, args.limit, args.offset)
            end = args.offset + args.limit
            result.update(rows=rows, total=total, next_offset=end if end < total else None)
        else:
            if (cmd in ("context", "find", "read", "refs", "impact", "diff")) != bool(q):
                raise ValueError("invalid_query")
            if args.max_bytes is not None and (cmd != "context" or args.max_bytes < 2):
                raise ValueError("invalid_budget")
            if cmd == "diff" and args.cache_dir and args.cache_dir.expanduser().resolve().is_relative_to(Path(q).resolve()):
                raise ValueError("storage_inside_target")
            index = Index(args.root.resolve(), args.language, args.cache_dir)
            result["warnings"] = index.warnings
            if index.cache_stats:
                result["cache"] = index.cache_stats
            if cmd == "batch":
                rows = batch(index, sys.stdin, args.limit, args.offset)
                result.update(total=len(rows), rows=rows, next_offset=None)
            elif cmd == "diff":
                other = Index(Path(q).resolve(), args.language, args.cache_dir)
                result["warnings"].extend(dict(w, side="after") for w in other.warnings)
                rows = compare(index, other)
            else:
                rows = index.query(cmd, q)
            if cmd != "batch":
                end = args.offset + args.limit
                if args.max_bytes:
                    size = 2
                    end = args.offset
                    for row in rows[args.offset:args.offset + args.limit]:
                        size += len(json.dumps(row, separators=(",", ":"))) + int(end > args.offset)
                        if size > args.max_bytes:
                            if end == args.offset:
                                raise ValueError("budget_too_small")
                            break
                        end += 1
                result.update(total=len(rows), rows=rows[args.offset:end],
                              next_offset=end if end < len(rows) else None)
    except (sqlite3.Error, ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        result["error"] = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
    if args.format == "json":
        print(json.dumps(result, separators=(",", ":")))
    else:
        for row in result["rows"]:
            print(row.get("source", row) if isinstance(row, dict) else row)
        for warning in result["warnings"]:
            print("warning", warning, file=sys.stderr)
        if "error" in result:
            print(result["error"], file=sys.stderr)
        if result.get("next_offset") is not None:
            print("--offset", result["next_offset"], file=sys.stderr)
    return 1 if "error" in result else 0
