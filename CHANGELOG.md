# Project Mapper 1.0.0

Stable CLI with 12 language and syntax targets, optional incremental indexing, compact queries, local notes and a read-only MCP server. Download the complete ZIP for tests, examples and optional dependency lists.

Versão estável com 12 linguagens e variantes, cache incremental opcional, busca compacta, notas e servidor MCP. O ZIP completo inclui os testes, exemplos e listas de dependências opcionais.

# Project Mapper 0.8.0

Use serve ROOT for a read-only MCP stdio server after installing requirements-mcp.txt. The navigate tool cannot change the root or access notes.

O comando serve PASTA abre um servidor MCP local por stdio após instalar requirements-mcp.txt. A ferramenta navigate não lê notas nem altera a pasta raiz.

# Project Mapper 0.7.0

Explicit notes outside the project. Use remember ROOT KEY --memory-dir DIR with stdin, recall ROOT [KEY] or forget ROOT KEY with the same option. No secrets.

Notas locais em texto simples ficam fora do projeto. Use remember, recall e forget com --memory-dir. Não armazene segredos.

# Project Mapper 0.6.0

Added C, C++, Rust and Go. Resolve quoted local includes, Rust mod files and Go package directory suffixes.

C, C++, Rust e Go agora têm análise de símbolos e estimativas de dependência local.

# Project Mapper 0.5.0

Java, Kotlin and C# use optional grammars in requirements-languages.txt. Import edges are local package and namespace hints.

Java, Kotlin e C# usam as gramáticas opcionais de requirements-languages.txt. A análise estima dependências locais por pacote ou namespace.

# Project Mapper 0.4.0

Try context examples/shop cart --max-bytes 1000 for ranked read targets. Budget covers compact JSON rows only.

Use context examples/shop cart --max-bytes 1000 para obter os símbolos mais relevantes. O limite cobre apenas a lista JSON de resultados.

# Project Mapper 0.3.0

Use --cache-dir DIR outside the target for opt-in SQLite symbol caching. Every run hashes files and rebuilds edges.

Use --cache-dir PASTA fora do projeto para reutilizar a análise dos arquivos inalterados. O banco guarda identificadores e caminhos, sem corpos das funções.

# Project Mapper 0.2.0

Navigate JS, JSX, TS and TSX with optional Tree-sitter grammars. Run up to 32 queries against one in-memory index with batch. Python-only analysis still uses the standard library. Install web support with `python -m pip install -r requirements-web.txt` from the complete ZIP. See examples/web and examples/queries.json.

A versão 0.2.0 adiciona análise de projetos web e consultas em lote. O ZIP inclui os exemplos, os 26 testes, o guia em português e a lista de dependências opcionais. A branch desta versão é release/v0.2.0.

## Previous releases

# Project Mapper 0.1.1

Fix directory detection on Windows with Python 3.10 and 3.11. Use this release in place of 0.1.0 on those interpreters.

Correção de compatibilidade no Windows com Python 3.10 e 3.11. Use esta versão no lugar da 0.1.0 nesses ambientes.

# Project Mapper 0.1.0

First Python release. Ten CLI commands cover symbol lookup, source extraction, import review and inventory comparison. JSON is the default output.

Download the ZIP to try the synthetic store and run the included tests with `python -m unittest discover -s tests -v`. Use the PYZ for standalone queries with Python 3.10+ and Git in Git worktrees. Compare downloads with SHA256SUMS. See tests.txt for the build's test run.

O ZIP inclui o guia README.pt-BR.md, uma loja fictícia e testes. Para começar, extraia o pacote e rode `python -m project_mapper summary examples/shop`.
