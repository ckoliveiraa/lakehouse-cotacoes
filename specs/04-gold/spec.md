# Spec 04 · Silver → Gold

- **Gera:** `04_gold.py`, na raiz do repositório (vai para `src/` no 4.7, com o bundle)
- **Segue:** `specs/constituicao.md`
- **Depende de:** spec 03 (`silver.cotacoes`)
- **Tarefa no Job:** `gold`, depois de `silver` (última)

## Objetivo

Entregar duas tabelas prontas para perguntas de negócio, recalculadas inteiras a cada execução: são pequenas e assim nunca ficam diferentes da Silver.

## Entradas

- `{catalogo}.silver.cotacoes` (a quarentena não entra).
- Parâmetro `catalogo`.

## Saídas

**`{catalogo}.gold.cambio_diario`**, uma linha por dia, em **PySpark**:

| Coluna | Regra |
|---|---|
| `data` | |
| `dolar_em_reais` | valor de `DEXBZUS` |
| `euro_em_dolares` | valor de `DEXUSEU` |
| `euro_em_reais` | `dolar_em_reais × euro_em_dolares`, arredondado a 4 casas, `DECIMAL(10,4)` |

**`{catalogo}.gold.cambio_mensal`**, uma linha por mês e moeda (`Dólar`, `Euro`, os dois em reais), em **SQL**: `mes`, `moeda`, `dias`, `media` (4 casas), `minimo`, `maximo`, `primeiro`, `ultimo`, `variacao_pct` (2 casas).

## Requisitos

1. Diário: `pivot` de `serie` com os valores fixos `["DEXBZUS", "DEXUSEU"]`; ficam só os dias com as duas cotações. Gravar com `overwrite` e `overwriteSchema`; comentário na tabela.
2. Mensal: `CREATE OR REPLACE TABLE … AS` a partir do diário, com as duas moedas em formato longo (`UNION ALL`). `mes` = `date_trunc('MONTH', data)`. `primeiro` e `ultimo` com `min_by(valor, data)` e `max_by(valor, data)`. `variacao_pct` = (`ultimo` / `primeiro` − 1) × 100. Comentário na tabela.
3. Mostrar no fim os seis meses mais recentes (12 linhas).

## Critérios de aceite

Com a Silver do curso (dados até 04/12/2026):

- [ ] `cambio_diario`: 2.729 dias. Em 04/12/2026: dólar 5,6746 · euro em dólares 1,0841 · euro em reais 6,1518.
- [ ] `cambio_mensal`: 264 linhas (132 meses × 2 moedas).
- [ ] Maior `variacao_pct` do dólar: março de 2020, 15,79%.
- [ ] Rodar de novo dá os mesmos números.

## Fora do escopo

- Gold incremental (com `MERGE`): desnecessária neste volume.
- Painéis.

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/04-gold/spec.md`. Gere `04_gold.py` como notebook Databricks em formato `.py`, seguindo a constituição. Não invente requisitos fora da spec. No fim, liste como cada critério de aceite pode ser conferido.
