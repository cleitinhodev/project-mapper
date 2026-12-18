"""Build the portable CLI and the complete test kit from an explicit allowlist."""
import hashlib
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from project_mapper import __version__

FILES = """
README.md README.pt-BR.md LICENSE AGENTS.md tool.json CHANGELOG.md
.gitignore .github/workflows/ci.yml .github/workflows/release.yml
docs/cli.md docs/response.schema.json tools/release.py tools/measure.py
tests/test_mapper.py examples/shop/app.py examples/shop/cart.py examples/shop/pricing.py
project_mapper/__main__.py project_mapper/__init__.py project_mapper/cli.py
project_mapper/web.py requirements-web.txt tests/test_web.py examples/queries.json
examples/web/pricing.ts examples/web/Cart.tsx examples/web/index.js examples/web/App.jsx
project_mapper/cache.py tests/test_cache.py
tests/test_context.py
project_mapper/languages.py requirements-languages.txt tests/test_languages.py

project_mapper/memory.py tests/test_memory.py
project_mapper/server.py requirements-mcp.txt tests/test_mcp.py
tools/check.py tools/publish.py tools/benchmark.py
tests/test_stable.py
""".split()


def add(archive, name, content):
    info = ZipInfo(name)
    info.external_attr = 0o100644 << 16
    archive.writestr(info, content, compress_type=ZIP_DEFLATED)


def build():
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    stem = f"project-mapper-{__version__}"
    cli, kit = out / (stem + ".pyz"), out / (stem + ".zip")
    with ZipFile(kit, "w") as bundle, ZipFile(cli, "w") as app:
        for name in FILES:
            content = (ROOT / name).read_bytes()
            add(bundle, stem + "/" + name, content)
            if name.startswith("project_mapper/") or name == "LICENSE":
                add(app, name, content)
        add(app, "__main__.py", b"from project_mapper.cli import main\nraise SystemExit(main())\n")
    report = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                            cwd=ROOT, capture_output=True, text=True)
    print(report.stderr, flush=True)
    report.check_returncode()
    tests = out / "tests.txt"
    tests.write_text(report.stderr, encoding="utf-8")
    subprocess.run([sys.executable, str(cli), "summary", "examples/shop"], cwd=ROOT, check=True)
    (out / "SHA256SUMS").write_bytes("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in (cli, kit, tests)).encode())


if __name__ == "__main__":
    build()
