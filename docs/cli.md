# CLI contract v1

Run `python -m project_mapper COMMAND ROOT [QUERY] [--limit N] [--offset N] [--format json|text]`. For a portable download replace `-m project_mapper` with its PYZ path. Use the project directory containing packages as ROOT. All paths returned use forward slashes relative to ROOT.

| Command | Query | Rows |
|---|---|---|
| summary | none | Counts plus first ten paths in lexical order |
| stats | none | Indexed files, symbols, lines and local import edges |
| tree | none | Flat sorted indexed paths |
| scan | none | Path, qualified name, AST kind, 1-based inclusive start and end |
| find | substring | Case-insensitive matches on qualified names |
| read | [path:]qualified.name | One exact definition with source, including decorators and original indentation |
| refs | identifier | Path and line of possible loads, attribute reads and from-imports |
| deps | none | Each path and its sorted direct local imports |
| impact | path | Reverse import closure, shortest distance first, origin excluded |
| diff | second directory | Removed then added triples of path, name and kind |

[JSON envelope](response.schema.json) has schema 1. The default first page holds up to 50 rows. total counts all matching rows. next_offset is null on the last page. Warnings are outside pagination. Text mode is for inspection and may omit metadata.

## Interpretation

Definitions include nested classes, sync and async functions, and simple module-level name assignments. Multiple bindings may be ambiguous. Source is line-based, so adjacent statements sharing a line can appear together. Duplicate definitions of the same kind collapse in diff. Signature and body edits are outside diff coverage.

The resolver matches dotted modules under root and src/, including relative imports and package initializers. It uses the longest available local prefix. External packages, dynamic imports, implicit package execution and runtime dispatch are outside the model. Aliases and shadowing can distort references. Syntax depends on the running Python version.

## File boundaries

Hidden paths, nested Git repositories, symbolic links, common environment/build directories and selected sensitive names are skipped. See SKIP in project_mapper/cli.py. In Git worktrees, git check-ignore --no-index applies even to tracked files. Standalone folders do not apply .gitignore. Git failures stop the scan. Files exceeding 2,000,000 bytes and parse failures yield warnings. Filtered paths do not yield warnings.

Use a stable, trusted checkout or an isolated sandbox. This is neither a secret scanner nor an isolation mechanism. Source parsing can exhaust resources. Never run downloaded tools in a privileged environment. The index retains decoded source in memory for one invocation.

## Web mode and batches (0.2.0)

Choose `--language all` (default), `python` or `web`. Web uses the grammars pinned in requirements-web.txt for UTF-8 .js, .jsx, .mjs, .cjs, .ts, .tsx, .mts and .cts. A missing grammar or rejected parse produces a file warning. Python-only mode skips all web files. Keep the interpreter and installed grammars consistent when comparing snapshots.

Named functions, class methods, interfaces, types, enums, arrow bindings and simple top-level variables are indexed. Anonymous exports and destructuring can be absent. Read returns full lines and may include sibling declarations. Web refs are identifier candidates and can include type names, parameters and properties.

Relative imports, re-exports and literal require/import calls are matched against indexed paths. Resolution tries exact names, JS-to-TS source substitutions, extensions and directory index files. Package exports, tsconfig aliases, computed paths and runtime module resolution are outside coverage. Unresolved edges are omitted.

`batch ROOT` consumes a JSON array of 1–32 argument arrays on stdin. Example input is in examples/queries.json. Each entry is a command with its query if required. Nested batch and diff are excluded. Limit and offset apply independently to each inner result. Outer rows retain request order. Invalid request shape fails the batch. A valid request whose symbol is missing returns a nested error while other requests continue. Inspect every row even on exit 0.

## 1.0 extensions

`--language` accepts all, python, web, java, kotlin, csharp, c, cpp, rust or go. Use all for mixed .h and .cpp projects. The selectors match file suffixes. Optional languages use UTF-8 and Tree-sitter. MissingLanguageParser, MissingWebParser or SyntaxError indicates skipped files. Name-based references can include declarations and unrelated matches.

Java and Kotlin match explicit local package imports within a language. C# matches using directives to namespaces. C/C++ resolve quoted includes relative to the file and project root. Headers ending in .h use C. Rust follows external mod declarations. Go compares import suffixes with package directories. These are approximate edges without build configuration, generated sources, type checking or external dependency lookup. Some anonymous symbols, overloads, macros and implicit imports cannot be resolved.

`context ROOT "term term"` matches all whitespace-separated terms against names and paths, preferring exact leaf names. Rows contain at and lines. Pass at to read. --max-bytes bounds the serialized compact JSON rows array only, excluding metadata and warnings. Increase it on budget_too_small. Use next_offset for more. Batch accepts context, without a byte budget. Limits range from 1 to 1000000 rows.

`--cache-dir DIR` uses an external SQLite file per root and language selection. Content, mapper version, Python and parser versions invalidate entries. Hits avoid parsing, but files are still read and the graph rebuilt. Errors and removed files are pruned. Do not share the directory or use a database from an untrusted source. Remove the index database while idle to reset it. SQLite storage and notes are unencrypted.

`remember ROOT KEY --memory-dir DIR` upserts 1–8192 characters from stdin. Use ASCII letters, digits, period, underscore or hyphen in keys up to 80 characters. `recall ROOT [KEY]` returns metadata or one note and `forget ROOT KEY` deletes one entry. Both require the same --memory-dir. Root identity is the resolved absolute path. Notes are never added to queries automatically. Use separate directories for different trust domains.

## Local MCP

Install requirements-mcp.txt and any desired grammars. Replace both example paths below with absolute paths. Configure a trusted interpreter and a stable, authorized target. This example uses the portable release. Clients may use different configuration formats.

```json
{
  "mcpServers": {
    "mapper": {
      "command": "/absolute/venv/bin/python",
      "args": ["/absolute/project-mapper-1.0.0.pyz", "serve", "/absolute/project"]
    }
  }
}
```

The stdio server exposes navigate with command, query, limit (1–100) and offset. Try `{"command":"summary"}`. One fresh scan per call. No remote listener, root override, arbitrary file reads, batch, diff, notes or cache. Source snippets may still contain secrets. The fixed root is not an OS sandbox. Output contains rows, warnings, total and next_offset or an error field.
