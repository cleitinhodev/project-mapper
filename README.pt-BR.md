# Project Mapper em português

O comando serve PASTA abre um servidor MCP local por stdio após instalar requirements-mcp.txt. A ferramenta navigate não lê notas nem altera a pasta raiz.

Notas locais em texto simples ficam fora do projeto. Use remember, recall e forget com --memory-dir. Não armazene segredos.

C, C++, Rust e Go agora têm análise de símbolos e estimativas de dependência local.

Java, Kotlin e C# usam as gramáticas opcionais de requirements-languages.txt. A análise estima dependências locais por pacote ou namespace.

Use context examples/shop cart --max-bytes 1000 para obter os símbolos mais relevantes. O limite cobre apenas a lista JSON de resultados.

Use --cache-dir PASTA fora do projeto para reutilizar a análise dos arquivos inalterados. O banco guarda identificadores e caminhos, sem corpos das funções.

[English](README.md) · [Guia para agentes](AGENTS.md) · [Comandos](docs/cli.md) · [Downloads](../../releases/latest)

Quer corrigir o preço de uma loja sem enviar todo o código para uma IA? O Project Mapper localiza a função, mostra o trecho exato e indica quais arquivos podem depender dela. Funciona offline. Ele lê a estrutura do código Python sem importar os módulos analisados.

## Novidades da 0.8.0

Agora você pode navegar também por JavaScript, TypeScript, JSX e TSX. O modo Python continua sem pacotes externos. Para analisar projetos web, abra a pasta do ZIP extraído e instale uma vez os analisadores opcionais no mesmo ambiente Python que usará para rodar o Mapper.

```sh
python -m pip install -r requirements-web.txt
python -m project_mapper impact examples/web pricing.ts
python -m project_mapper read examples/web pricing.ts:total --format text
```

A função total soma os preços. Se ela mudar, confira primeiro Cart.tsx, depois o arquivo index.js que reexporta o componente e, por último, a tela App.jsx. A ferramenta encontra esse caminho sem instalar as dependências da loja ou executar seu código.

Use `--language python` ou `--language web` para restringir a busca. Por padrão, os dois grupos entram na análise. Se aparecer MissingWebParser, a análise está incompleta. Instale os pacotes acima antes de confiar no resultado. Imports com aliases de configuração e caminhos calculados podem ficar de fora.

### Quatro consultas em uma leitura

O comando batch aceita de 1 a 32 consultas em JSON pela entrada padrão. No PowerShell, use o exemplo abaixo.

```powershell
Get-Content -Raw examples/queries.json | python -m project_mapper batch examples/web
```

No Bash ou cmd, rode `python -m project_mapper batch examples/web < examples/queries.json`. O resultado inclui o resumo, a localização da função, o código e os arquivos que podem ser afetados. Cada resposta pode trazer seu próprio erro.

### Histórico de versões

Cada nova versão é desenvolvida em uma branch como `release/v0.8.0`. A tag `v0.8.0` marca o código publicado. Para consultar a versão anterior em outra pasta sem alterar sua cópia de trabalho, use `git worktree add --detach ../mapper-0.1.1 v0.1.1` em um clone com as tags disponíveis.

## Primeiro teste em dois minutos

Use Python 3.10 ou superior. Se estiver trabalhando dentro de um repositório Git, instale também o Git. Baixe o ZIP completo, extraia e abra o terminal na pasta deste README. No Windows, se necessário, troque `python` por `py -3`.

```sh
python -m project_mapper summary examples/shop
python -m project_mapper find examples/shop total
python -m project_mapper read examples/shop pricing.py:total --format text
python -m project_mapper impact examples/shop pricing.py
```

A loja fictícia tem três arquivos e cinco símbolos. A busca encontra a função total em pricing.py. O terceiro comando mostra as linhas 4 e 5. O último indica que cart.py importa o cálculo diretamente e que app.py depende dele por meio do carrinho. Se mudar o arredondamento, vale testar o fechamento da compra nos dois lugares.

Para usar em outro projeto, substitua examples/shop pelo caminho da pasta, entre aspas se houver espaços. Para usar só o arquivo portátil da release, rode `python project-mapper-0.8.0.pyz summary "CAMINHO_DA_PASTA"`.

| Comando | Quando usar |
|---|---|
| summary / stats | Conferir o tamanho do projeto e a cobertura da leitura |
| tree / scan | Listar caminhos ou definições com linhas inicial e final |
| find / read | Procurar parte do nome ou extrair a definição exata |
| refs / deps | Encontrar possíveis usos de um nome ou imports locais |
| impact / diff | Estimar o alcance de uma mudança ou comparar nomes definidos em duas pastas |

O formato padrão é JSON. Use `--format text` para ler trechos no terminal. Use `--limit 10` para receber até dez resultados e `--offset 10` para começar no décimo primeiro.

## Como verificar

Confira o SHA-256 do download com `Get-FileHash NOME_DO_ARQUIVO` no PowerShell ou `sha256sum NOME_DO_ARQUIVO` no Linux. Compare com SHA256SUMS da mesma versão. Dentro do ZIP extraído, execute os comandos abaixo.

```sh
python -m unittest discover -s tests -v
python tools/measure.py
python tools/release.py
```

O primeiro roda os testes. O segundo compara o tamanho em bytes de um arquivo com o JSON de um método já conhecido. O terceiro gera os pacotes em dist/ e registra os testes. A economia real de contexto depende do modelo e de quantas consultas você fizer.

## Limites importantes

Cada consulta analisa novamente a pasta em memória. Confira sempre o campo warnings. Um arquivo com sintaxe incompatível pode ficar de fora. A análise de referências compara nomes e pode confundir funções homônimas. O impacto considera imports locais e pode perder usos dinâmicos. O diff mostra nomes adicionados e removidos, sem comparar o corpo das funções.

O programa ignora vários diretórios comuns, links simbólicos e arquivos acima de 2 MB. As regras do Git só se aplicam dentro de uma árvore de trabalho Git. Revise a saída antes de compartilhar. Até nomes de arquivos podem conter dados pessoais, e read pode mostrar segredos que estejam no código. Use apenas pastas autorizadas e execute a ferramenta a partir de uma pasta confiável.
