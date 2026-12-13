# Spec 03 · Bronze → Silver (com qualidade e quarentena)

- **Gera:** `03_silver.py`, na raiz do repositório (vai para `src/` no 4.7, com o bundle)
- **Segue:** `specs/constituicao.md`
- **Depende de:** spec 02 (`bronze.fred_series`)
- **Tarefa no Job:** `silver`, depois de `bronze`

## Objetivo

Transformar a Bronze em uma tabela tipada e confiável, com **uma linha por (`serie`, `data`)**. Cada linha é conferida antes de entrar; a que tem problema vai para a quarentena com o motivo, sem parar o pipeline.

## Entradas

- `{catalogo}.bronze.fred_series` inteira (pode ter cópias do mesmo dia).
- Parâmetro `catalogo`.

## Saídas

**`{catalogo}.silver.cotacoes`**, atualizada por `MERGE`:

| Coluna | Tipo | Regra |
|---|---|---|
| `serie` | STRING NOT NULL | código da FRED |
| `moeda` | STRING NOT NULL | `DEXBZUS` → "Dólar em reais (BRL por USD)" · `DEXUSEU` → "Euro em dólares (USD por EUR)" |
| `data` | DATE NOT NULL | |
| `valor` | DECIMAL(10,4) NOT NULL | `CHECK valor_positivo (valor > 0)` |
| `_ingestion_ts` | TIMESTAMP | da cópia escolhida |
| `_atualizado_em` | TIMESTAMP | momento da gravação |

Comentário em cada coluna e na tabela; `CLUSTER BY (serie, data)`.

**`{catalogo}.silver.cotacoes_quarentena`**, sobrescrita a cada execução: `serie`, `data` e `valor` (texto original da Bronze), `_motivo`, `_source_file`, `_ingestion_ts`, `_quarentena_em`.

## Requisitos

1. Criar a Silver com `CREATE TABLE IF NOT EXISTS` e adicionar a constraint `valor_positivo` só se ela ainda não existir (`SHOW TBLPROPERTIES`, chave `delta.constraints.valor_positivo`).
2. Descartar `valor = "."` (dia sem cotação na FRED: não é erro, não vai para a quarentena).
3. Tipar com `try_cast` (`DATE` e `DECIMAL(10,4)`): texto que não converte vira nulo em vez de derrubar o notebook.
4. **Conferência linha a linha**, nesta ordem; a primeira regra violada vira o `_motivo`:

   | Regra | `_motivo` |
   |---|---|
   | série é `DEXBZUS` ou `DEXUSEU` | `série desconhecida` |
   | data convertida | `data inválida` |
   | valor convertido | `valor não numérico` |
   | valor na faixa: `DEXBZUS` 2 a 10 · `DEXUSEU` 0,8 a 1,8 | `valor fora da faixa` |

   As faixas ficam num dicionário `FAIXAS` no início do notebook.
5. Linhas com `_motivo` vão para a quarentena (`overwrite`); só as aprovadas seguem. Mostrar a contagem total e por série e motivo.
6. Deduplicar as aprovadas: `row_number()` por (`serie`, `data`), ordenado por `_ingestion_ts` desc e, no empate, `_source_file` desc. Fica a 1. Mostrar por série: `linhas_bronze_validas`, `linhas_unicas`, `duplicatas_removidas`.
7. `MERGE` por (`serie`, `data`): atualiza só quando o valor mudou; insere o que não existe. Mostrar o resultado do `MERGE`.

## Critérios de aceite

Com a Bronze do curso (dados de 04/01/2016 a 04/12/2026, com a duplicata do Módulo 3):

- [ ] Quarentena: **0 linhas**.
- [ ] Por série: `linhas_bronze_validas` 2.961 · `linhas_unicas` 2.729 · `duplicatas_removidas` 232.
- [ ] Primeiro `MERGE`: 5.458 inseridas, 0 atualizadas. Segundo, com a mesma Bronze: 0 linhas afetadas.
- [ ] Teste: com a faixa do dólar em (2, 5), 1.597 linhas do dólar vão para a quarentena com `valor fora da faixa` (1.392 dias).
- [ ] Nenhum (`serie`, `data`) repetido em `silver.cotacoes`.

## Fora do escopo

- Apagar ou alterar a Bronze.
- Parar o Job por causa da quarentena (ela é para alguém olhar, não um erro).

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/03-silver/spec.md`. Gere `03_silver.py` como notebook Databricks em formato `.py`, seguindo a constituição. Não invente requisitos fora da spec. No fim, liste como cada critério de aceite pode ser conferido.
