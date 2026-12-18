# Project Mapper

Use serve ROOT for a read-only MCP stdio server after installing requirements-mcp.txt. The navigate tool cannot change the root or access notes.

Explicit notes outside the project. Use remember ROOT KEY --memory-dir DIR with stdin, recall ROOT [KEY] or forget ROOT KEY with the same option. No secrets.

Added C, C++, Rust and Go. Resolve quoted local includes, Rust mod files and Go package directory suffixes.

Java, Kotlin and C# use optional grammars in requirements-languages.txt. Import edges are local package and namespace hints.

Try context examples/shop cart --max-bytes 1000 for ranked read targets. Budget covers compact JSON rows only.

Use --cache-dir DIR outside the target for opt-in SQLite symbol caching. Every run hashes files and rebuilds edges.

[Português do Brasil](README.pt-BR.md) · [Agent guide](AGENTS.md) · [CLI reference](docs/cli.md) · [Machine manifest](tool.json) · [Downloads](../../releases/latest)

Find the code worth reading before filling a context window. Project Mapper parses local files with Python's AST and optional Tree-sitter grammars and returns compact JSON. It never imports the project under inspection. Python-only analysis requires no third-party packages.

## JavaScript, TypeScript, JSX and TSX

From the extracted kit, install the optional Tree-sitter packages once in your Python environment. Analysis then runs offline. No Node runtime or application dependencies are needed. With the PYZ, use the same interpreter and the requirements file from the matching kit.

```sh
python -m pip install -r requirements-web.txt
python -m project_mapper read examples/web pricing.ts:total --format text
python -m project_mapper impact examples/web pricing.ts
python -m project_mapper batch examples/web < examples/queries.json
```

Expect Cart.tsx, index.js and App.jsx at distances 1, 2 and 3. Batch reads up to 32 requests from stdin and shares one index. In PowerShell use `Get-Content -Raw examples/queries.json | python -m project_mapper batch examples/web`. Inspect nested errors and warnings. MissingWebParser means web coverage is incomplete. Use `--language python` to intentionally restrict analysis to Python.

## Versions

Each release has a development branch named `release/vX.Y.Z` and a tag `vX.Y.Z`. Review an older snapshot without changing your checkout with `git worktree add --detach ../mapper-0.1.1 v0.1.1`.

## Try a change in a tiny store

Use Python 3.10+ and Git for a Git checkout. Extract the complete release ZIP or clone this repository. Run from the folder containing this README. On Windows, substitute `py -3` for `python` if necessary.

Suppose the tax rate changed. Where is the price calculated and who might be affected?

```sh
python -m project_mapper summary examples/shop
python -m project_mapper find examples/shop total
python -m project_mapper read examples/shop pricing.py:total --format text
python -m project_mapper impact examples/shop pricing.py
```

The first command should report three files and five symbols. The third returns only the definition on lines 4–5. The last reports the cart one import away and the app two imports away. Inspect both before changing rounding behavior.

| Goal | Command after `python -m project_mapper` |
|---|---|
| Choose an entry point | `tree examples/shop` or `stats examples/shop` |
| List definitions in small batches | `scan examples/shop --limit 2 --offset 0` |
| Find possible uses | `refs examples/shop total` |
| See local import edges | `deps examples/shop` |
| Compare symbol inventories | `diff path/to/before path/to/after` |

## Downloads and checks

Choose the **ZIP** for source, tests, examples and documentation. Choose the **PYZ** for a single-file CLI. Run `python project-mapper-0.8.0.pyz summary /path/to/project` from outside the target. Compare the download's SHA-256 with the corresponding line of SHA256SUMS. Use `sha256sum FILE` on Linux or `Get-FileHash FILE` in PowerShell.

```sh
python -m unittest discover -s tests -v
python tools/measure.py
python tools/release.py
```

The last command builds the ZIP, PYZ, test log and checksums in dist/. The measurement compares the bytes of cli.py to the JSON returned for a known method. It excludes discovery calls and measures neither tokens nor latency. Each invocation rebuilds the graph and can reuse cached file analyses.

## What to trust

An import edge suggests a review target. Dynamic loading, aliases and runtime behavior can change actual impact. Check warnings before relying on empty results. Filenames, identifiers and source may contain sensitive data. Keep output local until reviewed. See [coverage and limits](docs/cli.md) and the [MIT license](LICENSE).
