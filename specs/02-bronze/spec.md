# Spec 02 · Landing → Bronze (Auto Loader)

- **Gera:** `02_bronze.py`, na raiz do repositório (vai para `src/` no 4.7, com o bundle)
- **Segue:** `specs/constituicao.md`
- **Depende de:** spec 01 (arquivos na landing)
- **Tarefa no Job:** `bronze`, depois de `ingestao_api`

## Objetivo

Ler só os arquivos JSON novos da landing, abrir a lista de observações em uma linha por dia e acrescentar na Bronze, guardando de onde e quando cada linha veio.

## Entradas

| O quê | Detalhe |
|---|---|
| Arquivos | `/Volumes/{catalogo}/bronze/landing/fred/{serie}/*.json` (um objeto JSON por arquivo, com a lista `observations`) |
| Parâmetro | `catalogo` |

## Saídas

Tabela `{catalogo}.bronze.fred_series`, só acrescenta:

| Coluna | Tipo | Origem |
|---|---|---|
| `serie` | STRING | nome da pasta do arquivo (`/fred/{serie}/`) |
| `data` | STRING | `observations[].date`, como veio |
| `valor` | STRING | `observations[].value`, como veio (`"."` = dia sem cotação) |
| `_source_file` | STRING | caminho do arquivo (`_metadata.file_path`) |
| `_ingestion_ts` | TIMESTAMP | momento da leitura |

## Requisitos

1. Auto Loader (`cloudFiles`, formato `json`, `multiLine=true`).
2. `schemaHints` forçando `observations` como `ARRAY<STRUCT<date: STRING, realtime_start: STRING, realtime_end: STRING, value: STRING>>`: tipar é papel da Silver.
3. Schema e checkpoint em `/Volumes/{catalogo}/bronze/landing/_controle/fred_series/` (subpastas `schema` e `checkpoint`).
4. Ler da pasta `/Volumes/{catalogo}/bronze/landing/fred` (sem curinga). A Bronze e o checkpoint já existem desde o Módulo 3, criados com esse mesmo caminho: trocar o caminho de origem de um checkpoint existente faz o Auto Loader reler ou falhar.
5. `explode` de `observations`: uma linha por dia.
6. `trigger(availableNow=True)` e `awaitTermination()`: processa o que há de novo e termina, como tarefa de Job.
7. Mostrar no fim: linhas antes, linhas depois e linhas novas.

## Critérios de aceite

- [ ] Rodar duas vezes seguidas sem arquivo novo: a segunda execução acrescenta 0 linhas.
- [ ] Um arquivo duplicado na landing (mesma janela pedida duas vezes) entra duas vezes: a Bronze guarda as duas cópias, cada uma com o seu `_source_file`.
- [ ] Nenhuma coluna de dado é convertida: `data` e `valor` continuam texto.

## Fora do escopo

- Remover duplicatas, tipar ou descartar o `"."` (Silver).
- `MERGE` na Bronze.

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/02-bronze/spec.md`. Gere `02_bronze.py` como notebook Databricks em formato `.py`, seguindo a constituição. Não invente requisitos fora da spec. No fim, liste como cada critério de aceite pode ser conferido.
