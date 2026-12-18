"""Private per-root symbol cache. No source bodies or executable serialization."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from importlib.metadata import version, PackageNotFoundError

from . import __version__


def database(folder, root, language, kind):
    folder = Path(folder).expanduser().resolve()
    root = root.resolve()
    if folder.is_relative_to(root):
        raise ValueError("storage_inside_target")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = hashlib.sha256(os.fsencode(root) + (b"" if kind == "notes" else b"\0") + language.encode()).hexdigest()
    path = folder / f"{kind}-{key}.sqlite3"
    if path.is_symlink():
        raise ValueError("storage_symlink")
    path.touch(mode=0o600, exist_ok=True)
    return sqlite3.connect(path, timeout=3)


class Cache:
    def __init__(self, folder, root, language):
        self.hits = self.misses = 0
        self.live = set()
        self.pending = []
        versions = [__version__, sys.version]
        for pkg in "tree-sitter javascript typescript java kotlin c-sharp c cpp rust go".split():
            try:
                versions.append(version(pkg if pkg == "tree-sitter" else "tree-sitter-" + pkg))
            except PackageNotFoundError:
                versions.append(None)
        self.salt = repr(versions).encode()
        self.db = database(folder, root, language, "index")
        self.db.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, digest TEXT, payload TEXT)")

    def load(self, path, data, parse):
        digest = hashlib.sha256(self.salt + data).hexdigest()
        row = self.db.execute("SELECT payload FROM files WHERE path=? AND digest=?", (path, digest)).fetchone()
        if row:
            self.hits += 1
            result = json.loads(row[0])
        else:
            self.misses += 1
            symbols, refs, imports = parse()
            result = symbols, sorted(refs), sorted(imports)
            self.pending.append((path, digest, json.dumps(result)))
        self.live.add(path)
        return result

    def finish(self):
        with self.db:
            old = {row[0] for row in self.db.execute("SELECT path FROM files")}
            self.db.executemany("DELETE FROM files WHERE path=?", [(p,) for p in old - self.live])
            self.db.executemany("INSERT OR REPLACE INTO files VALUES (?,?,?)", self.pending)
        return dict(hits=self.hits, misses=self.misses)
