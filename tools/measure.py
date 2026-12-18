"""Simple reproducible comparison of bytes returned for one lookup."""
import contextlib
import io
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from project_mapper.cli import main

if __name__ == "__main__":
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        status = main(["read", str(root / "project_mapper"), "cli.py:Index.query"])
    if status:
        raise SystemExit(status)
    print(json.dumps({"baseline": "cli.py", "source_bytes": (root / "project_mapper/cli.py").stat().st_size,
                      "query": "Index.query", "json_bytes": len(out.getvalue().encode())}))
