# Project Mapper 1.0

[English](README.md) · [Downloads](../../releases/latest) · [Guia de agentes](AGENTS.md) · [Referência técnica](docs/cli.md) · [Versões](CHANGELOG.md)

Use o Project Mapper para localizar uma função, ler o trecho certo e descobrir quais arquivos revisar antes de fazer uma mudança. O programa analisa a estrutura do código sem importar os módulos do projeto. Depois da instalação, funciona offline.

## Primeiro teste

Baixe o ZIP completo, extraia e abra o terminal na pasta deste guia. Use Python 3.10 ou superior e Git se estiver analisando um repositório Git. No Windows, se necessário, substitua python por py -3.

```sh
python -m project_mapper summary examples/shop
python -m project_mapper context examples/shop total --max-bytes 512
python -m project_mapper read examples/shop pricing.py:total --format text
python -m project_mapper impact examples/shop pricing.py
```

Imagine que você quer corrigir o arredondamento do imposto de uma loja. O resumo mostra três arquivos. A busca leva a pricing.py:total. A leitura exibe apenas a definição. O impacto aponta cart.py e depois app.py. Esses são bons candidatos para testar após a correção.

Substitua examples/shop pela raiz do projeto, entre aspas se houver espaços. Rode o Mapper a partir de uma pasta confiável. Para usar o arquivo portátil, execute `python project-mapper-1.0.0.pyz summary "PASTA"`.

## Linguagens e instalação

| Objetivo | Instalação |
|---|---|
| Python | Biblioteca padrão |
| JavaScript, JSX, TypeScript e TSX | `python -m pip install -r requirements-web.txt` |
| Todas as anteriores e Java, Kotlin, C#, C, C++, Rust e Go | `python -m pip install -r requirements-languages.txt` |
| Integração opcional com agentes por MCP | `python -m pip install -r requirements-mcp.txt` |

As listas estão no ZIP. Instale no mesmo ambiente virtual usado para executar a ferramenta. Faltou algum analisador? Consulte warnings. Use `--language python` ou `--language web` para restringir o escopo.

## Como economizar consultas

- Use **context** para classificar resultados por nome e caminho. O limite em bytes cobre a lista JSON de resultados. Para obter o código, passe o campo at ao comando read.
- Use **batch** para fazer até 32 consultas em uma leitura. Com os analisadores web instalados, no PowerShell execute `Get-Content -Raw examples/queries.json | python -m project_mapper batch examples/web`. No Bash ou cmd use `python -m project_mapper batch examples/web < examples/queries.json`.
- Acrescente **--cache-dir PASTA_PRIVADA** às consultas repetidas. O programa relê os arquivos para verificar alterações, reaproveita a análise sintática e recalcula as relações. A primeira análise pode ficar mais lenta.
- Use **scan**, **tree** e **stats** para inspecionar a estrutura. **find** busca por trecho do nome, **refs** aponta usos possíveis, **deps** lista dependências e **diff** compara símbolos adicionados ou removidos em duas pastas.

## Memória e agentes

Escolha uma pasta privada fora do projeto. No PowerShell, um exemplo com uma decisão fictícia seria

```powershell
"Arredondar ao fechar a compra" | python -m project_mapper remember examples/shop regra --memory-dir "$HOME/mapper-notas"
python -m project_mapper recall examples/shop regra --memory-dir "$HOME/mapper-notas"
python -m project_mapper forget examples/shop regra --memory-dir "$HOME/mapper-notas"
```

O comando remember substitui a nota de mesma chave. As notas ficam em texto simples e o cache contém nomes e caminhos. Evite dados pessoais e segredos. O servidor MCP usa `serve PASTA` e expõe apenas consultas de leitura. Veja o [exemplo de configuração](docs/cli.md#local-mcp).

## Verificação e limites

Compare o SHA-256 do download com SHA256SUMS usando Get-FileHash no PowerShell ou sha256sum no Linux. Rode `python -m unittest discover -s tests -v` para testar. Módulos opcionais ausentes podem gerar testes pulados. Use `python tools/check.py` para conferir todas as dependências e `python tools/benchmark.py` para medir o cache com 500 arquivos sintéticos.

Confira warnings antes de confiar em resultados vazios. Métodos homônimos, imports dinâmicos e configurações de compilação podem produzir resultados incompletos. O diff compara nomes, caminhos e tipos de símbolos. Revise a saída antes de compartilhar trechos. Cada versão tem uma branch release/vX.Y.Z e uma tag vX.Y.Z. Para consultar a anterior em outra pasta use `git worktree add --detach ../mapper-antigo v0.2.0`.
