# Project Mapper 1.0

[Português](README.pt-BR.md) · [Downloads](../../releases/latest) · [Agent guide](AGENTS.md) · [CLI contract](docs/cli.md) · [Manifest](tool.json) · [Changes](CHANGELOG.md)

Find a definition, extract its source and identify local files worth reviewing. Project Mapper reads syntax trees without importing target code. Output is compact JSON by default. The CLI needs Python 3.10+ and Git inside Git worktrees. Analysis runs offline after installation.

## Start with the sample store

Extract the complete release ZIP and open a terminal beside this README. On Windows replace python with py -3 if needed. Python analysis uses the standard library.

```sh
python -m project_mapper summary examples/shop
python -m project_mapper context examples/shop total --max-bytes 512
python -m project_mapper read examples/shop pricing.py:total --format text
python -m project_mapper impact examples/shop pricing.py
```

You should see three files, a match at pricing.py:total and two potential consumers. Cart imports pricing directly and app depends on cart. Check both when changing tax rounding. Replace examples/shop with the root containing your packages. Run from a trusted directory outside the analyzed project.

## Choose your installation

| Task | What to install |
|---|---|
| Python only | Extract the ZIP or run `python project-mapper-1.0.0.pyz summary ROOT` |
| JavaScript, JSX, TypeScript and TSX | `python -m pip install -r requirements-web.txt` |
| All parsers, including Java, Kotlin, C#, C, C++, Rust and Go | `python -m pip install -r requirements-languages.txt` |
| Optional MCP over stdio | `python -m pip install -r requirements-mcp.txt` |

Use the same virtual environment for installation and execution. Requirements are included in the ZIP. Optional grammars use native wheels and availability depends on the platform. Check warnings for skipped files and missing parsers.

## Choose the smallest query

| Goal | Arguments after python -m project_mapper |
|---|---|
| Inspect coverage | `summary ROOT`, `stats ROOT`, `tree ROOT` |
| Locate a definition | `context ROOT "cart pay"`, `find ROOT pay`, `scan ROOT --limit 10` |
| Read one definition | `read ROOT path:qualified.name` |
| Check candidate uses | `refs ROOT pay`, `deps ROOT`, `impact ROOT path` |
| Compare symbol inventories | `diff BEFORE AFTER` |
| Share one scan across known requests | `batch examples/web < examples/queries.json` in Bash or cmd |
| Reuse syntax analysis across processes | `summary ROOT --cache-dir PRIVATE_DIR` |
| Store a deliberate note from stdin | `remember ROOT key --memory-dir PRIVATE_DIR` |
| List, retrieve or remove a note | `recall ROOT [key]` or `forget ROOT key` with the same memory option |
| Serve one fixed project | `serve ROOT` with the [MCP configuration](docs/cli.md#local-mcp) |

Cache and notes are opt-in. Use private directories outside the target. Notes are plaintext. Cache entries include paths and identifiers. Review all outputs before sharing. Static edges can miss dynamic imports or include unrelated matches. Use a sandbox for untrusted code. See [limits](docs/cli.md).

## Test and reproduce

Verify SHA-256 against SHA256SUMS from the same release with sha256sum or Get-FileHash. The PYZ and ZIP are built from an allowlist. tests.txt records the build run.

```sh
python -m unittest discover -s tests -v
python tools/benchmark.py
python tools/measure.py
python tools/check.py
python tools/release.py
```

Optional suites skip if their dependencies are absent. check.py requires all adapters. benchmark.py generates 500 disposable Python files and checks reuse after three edits. measure.py compares bytes for one known method. Neither measures model tokens. Each release has a release/vX.Y.Z branch and a vX.Y.Z tag. To inspect an older tag in a separate directory use `git worktree add --detach ../mapper-old v0.2.0`. [MIT license](LICENSE).
