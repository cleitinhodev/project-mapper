"""Offline benchmark on generated sources. Times include hashing and SQLite I/O."""
from pathlib import Path
import sys
import json
import statistics
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from project_mapper.cli import Index


def measure(root, folder):
    start = time.perf_counter()
    index = Index(root, cache_dir=folder)
    elapsed = time.perf_counter() - start
    assert not index.warnings
    return index, round(elapsed * 1000, 2)


def run(count=500):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "sample"
        root.mkdir()
        folder = Path(temp) / "cache"
        for i in range(count):
            (root / f"file{i}.py").write_text("".join(
                f"def price{n}(x):\n    return round(x * {n} + {i})\n" for n in range(20)))
        baseline = statistics.median(measure(root, None)[1] for _ in range(3))
        _, cold = measure(root, folder)
        warm = statistics.median(measure(root, folder)[1] for _ in range(3))
        for i in range(3):
            with (root / f"file{i}.py").open("a") as file:
                file.write("changed = True\n")
        index, edited = measure(root, folder)
        assert index.cache_stats == dict(hits=count-3, misses=3)
        assert len(index.query("find", "changed")) == 3
        print(json.dumps(dict(files=count, uncached_ms=baseline, cold_ms=cold,
                              warm_ms=warm, edited_ms=edited, **index.cache_stats)))


if __name__ == "__main__":
    run()
