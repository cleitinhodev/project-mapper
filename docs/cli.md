# CLI contract v1

Run `python -m project_mapper COMMAND ROOT [QUERY] [--limit N] [--offset N] [--format json|text]`. For a portable download replace `-m project_mapper` with its PYZ path. Use the project directory containing packages as ROOT. All paths returned use forward slashes relative to ROOT.

| Command | Query | Rows |
|---|---|---|
| summary | none | Counts plus first ten paths in lexical order |
| stats | none | Indexed files, symbols, lines and local import edges |
| tree | none | Flat sorted Python file paths |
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
