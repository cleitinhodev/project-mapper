"""Explicit local notes. Never inject notes into source analysis or MCP."""
import re
import sys
from .cache import database


def notes(root, folder, action, key, limit, offset):
    if not folder or not root.is_dir():
        raise ValueError("memory_requires_root_and_private_directory")
    if action not in ("remember", "recall", "forget"):
        raise ValueError("invalid_action")
    if key and not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", key):
        raise ValueError("invalid_key")
    if not key and action != "recall":
        raise ValueError("missing_key")
    db = database(folder, root, ":memory", "notes")
    try:
        with db:
            db.execute("PRAGMA secure_delete=ON")
            db.execute("CREATE TABLE IF NOT EXISTS notes(key TEXT PRIMARY KEY, value TEXT, updated TEXT)")
            if action == "remember":
                value = sys.stdin.read(8193)
                if not value.strip() or len(value) > 8192:
                    raise ValueError("invalid_note_length")
                db.execute("INSERT OR REPLACE INTO notes VALUES(?,?,CURRENT_TIMESTAMP)", (key, value))
                return [dict(key=key, saved=True)], 1
            if action == "forget":
                count = db.execute("DELETE FROM notes WHERE key=?", (key,)).rowcount
                return [dict(key=key, deleted=bool(count))], 1
            if key:
                item = db.execute("SELECT value, updated FROM notes WHERE key=?", (key,)).fetchone()
                if not item:
                    raise ValueError("unknown_key")
                return [dict(key=key, value=item[0], updated=item[1])], 1
            total = db.execute("SELECT count(*) FROM notes").fetchone()[0]
            rows = db.execute("SELECT key,updated FROM notes ORDER BY key LIMIT ? OFFSET ?", (limit, offset))
            return [dict(key=k, updated=t) for k, t in rows], total
    finally:
        db.close()
