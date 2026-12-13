# lakehouse-cotacoes

Coleta diária do dólar e do euro na API da FRED, organizada em camadas Bronze, Silver e Gold, para consulta em SQL.

> Projeto da disciplina. Roda na Databricks Free Edition, com computação serverless.

## O que ele entrega

| Tabela | Para que serve |
|---|---|
| `gold.cambio_diario` | Uma linha por dia com `dolar_em_reais`, `euro_em_dolares` e `euro_em_reais`. Só entram dias com as duas cotações. |
| `gold.cambio_mensal` | Uma linha por mês e moeda (`Dólar`, `Euro`, os dois em reais) com `dias`, `media`, `minimo`, `maximo`, `primeiro`, `ultimo` e `variacao_pct`. |

Mês de maior alta do dólar:

```sql
SELECT mes, variacao_pct
FROM lakehouse_cotacoes.gold.cambio_mensal
WHERE moeda = 'Dólar'
ORDER BY variacao_pct DESC
LIMIT 1;
```

## Arquitetura

```mermaid
flowchart LR
    api["API FRED<br/>DEXBZUS · DEXUSEU"] --> landing["landing<br/>Volume com JSON bruto"]
    landing --> bronze["bronze.fred_series"]
    bronze --> silver["silver.cotacoes"]
    bronze -.-> quarentena["silver.cotacoes_quarentena"]
    silver --> gold["gold.cambio_diario<br/>gold.cambio_mensal"]
```

O Job `pipeline_cotacoes_diario` roda as quatro tarefas em sequência (`ingestao_api` → `bronze` → `silver` → `gold`), todo dia às 9h de Brasília. Ele é definido como código num Databricks Asset Bundle.

| Camada | Regra |
|---|---|
| landing | Cada resposta da API é guardada como veio, num arquivo JSON novo por série e execução: `/Volumes/{catalogo}/bronze/landing/fred/{serie}/`. |
| Bronze | O Auto Loader lê só os arquivos novos e grava uma linha por dia. Tudo fica como texto, e a tabela só recebe linhas novas, com `_source_file` e `_ingestion_ts`. |
| Silver | Tipa (`DATE`, `DECIMAL(10,4)`) e confere cada linha. As reprovadas vão para a quarentena com o motivo. Deixa uma linha por (`serie`, `data`) e grava com `MERGE`. |
| Gold | Recalculada inteira a partir da Silver a cada execução. |

## Fonte de dados

Os dados vêm da [FRED](https://fred.stlouisfed.org/) (Federal Reserve Bank of St. Louis), desde `2016-01-01`.

| Série | O que é | Frequência |
|---|---|---|
| [`DEXBZUS`](https://fred.stlouisfed.org/series/DEXBZUS) | Reais por dólar (BRL por USD) | Diária (dias úteis) |
| [`DEXUSEU`](https://fred.stlouisfed.org/series/DEXUSEU) | Dólares por euro (USD por EUR) | Diária (dias úteis) |

Euro em reais = `DEXBZUS × DEXUSEU`.

## Estrutura do repositório

```text
lakehouse-cotacoes/
├── README.md                          # este arquivo
├── databricks.yml                     # bundle: variável catalogo, alvos dev e prod
├── resources/
│   └── pipeline_cotacoes.job.yml      # Job diário com as quatro tarefas
├── src/
│   ├── 01_ingestao_api.py             # API FRED → landing
│   ├── 02_bronze.py                   # landing → Bronze (Auto Loader)
│   ├── 03_silver.py                   # Bronze → Silver, com quarentena
│   └── 04_gold.py                     # Silver → Gold
└── specs/
    ├── constituicao.md                # regras que valem para todas as specs
    ├── 01-ingestao-api/spec.md
    ├── 02-bronze/spec.md
    ├── 03-silver/spec.md
    ├── 04-gold/spec.md
    ├── 05-bundle-job/spec.md
    └── 06-readme/spec.md              # spec deste README
```

## Como rodar

### Pré-requisitos

- Workspace Databricks com Unity Catalog (a [Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition) serve).
- [Databricks CLI](https://docs.databricks.com/aws/en/dev-tools/cli/) [autenticada](https://docs.databricks.com/aws/en/dev-tools/cli/authentication) no seu workspace.
- [Chave da API da FRED](https://fred.stlouisfed.org/docs/api/api_key.html), que é gratuita.

### Passo 1 · Catálogo e segredo

Crie o catálogo, o secret scope e o segredo. O último comando pede o valor da chave.

```bash
databricks catalogs create lakehouse_cotacoes
databricks secrets create-scope lakehouse_cotacoes
databricks secrets put-secret lakehouse_cotacoes fred_api_key
```

O código lê a chave com `dbutils.secrets.get`. Ela nunca fica no código nem no Git. Os schemas `bronze`, `silver` e `gold` e o Volume da landing são criados na primeira execução.

### Passo 2 · Implantar e rodar o Job

```bash
databricks bundle validate
databricks bundle deploy
databricks bundle run pipeline_cotacoes
```

O alvo padrão é `dev`. Nele, o Job ganha o prefixo `[dev seu_usuario]` e a agenda fica pausada.

Para produção, use o alvo `prod`. Ele só implanta a partir da branch `main`, e o Job roda o código da `main` no GitHub, não os arquivos enviados pelo deploy.

```bash
databricks bundle deploy -t prod
```

Para usar outro catálogo, passe a variável `catalogo`. O catálogo precisa existir.

```bash
databricks bundle deploy --var="catalogo=outro_catalogo"
```

Veja a [documentação de Asset Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/) para mais opções.

### Passo 3 · Conferir a quarentena

No SQL Editor:

```sql
SELECT serie, _motivo, count(*) AS linhas
FROM lakehouse_cotacoes.silver.cotacoes_quarentena
GROUP BY serie, _motivo
ORDER BY serie, _motivo;
```

Com dados normais, o resultado vem vazio.

## Como foi construído: SDD com IA

O projeto segue Spec-Driven Development. Primeiro se escreve a spec, com o quê, o porquê e critérios de aceite que dá para conferir. Depois uma IA gera o código a partir da spec e da [constituição](specs/constituicao.md). Por fim, uma pessoa roda o código e confere cada critério. Se algo não bate, corrige-se a spec e o código é gerado de novo. A spec é a fonte da verdade e fica no Git junto com o código.

| Spec | Arquivo gerado |
|---|---|
| [`01-ingestao-api`](specs/01-ingestao-api/spec.md) | `src/01_ingestao_api.py` |
| [`02-bronze`](specs/02-bronze/spec.md) | `src/02_bronze.py` |
| [`03-silver`](specs/03-silver/spec.md) | `src/03_silver.py` |
| [`04-gold`](specs/04-gold/spec.md) | `src/04_gold.py` |
| [`05-bundle-job`](specs/05-bundle-job/spec.md) | `databricks.yml`, `resources/pipeline_cotacoes.job.yml`, `.gitignore` |
| [`06-readme`](specs/06-readme/spec.md) | `README.md` |

## Decisões de projeto

**A Bronze aceita duplicatas, e a Silver deixa uma linha por (`serie`, `data`).**
Se a ingestão roda de novo, por uma nova tentativa do Job, o mesmo dia pode chegar duas vezes. A Bronze guarda as duas cópias, e a Silver fica com a mais recente. Por isso a nova tentativa é segura.

**A Bronze só acrescenta.**
Ela é o registro fiel do que chegou, como texto e com o arquivo de origem. Qualquer camada acima pode ser refeita a partir dela.

**Quarentena em vez de parar tudo.**
Uma linha com problema vai para `silver.cotacoes_quarentena` com o `_motivo`, e o resto segue. A quarentena é para alguém olhar, não um erro do Job.

**A Silver usa `MERGE`, e a Gold é recalculada.**
O `MERGE` por (`serie`, `data`) só altera o que mudou, então rodar duas vezes não muda nada. A Gold é pequena, e recalcular tudo garante que ela nunca fica diferente da Silver.

**A carga é incremental pela maior data da Bronze.**
Cada série pede à API só os dias depois da última data já carregada. Sem dia novo, nenhum arquivo é gravado.

**Dias sem cotação (`"."`).**
A FRED usa `"."` em feriados. A Bronze guarda o texto como veio, e a Silver descarta essas linhas sem mandá-las para a quarentena.

## Limitações e próximos passos

- A chamada à API não tenta de novo com espera. Se ela falha, o Job faz uma nova tentativa da tarefa inteira depois de um minuto.
- Revisões da FRED só são captadas dentro da janela pedida. Um valor já carregado que a FRED corrija depois não volta.
- Próximos passos:
  - Lakeflow Declarative Pipelines com *expectations* no lugar da conferência manual.
  - CI rodando `databricks bundle validate` a cada pull request.
  - Painel sobre a Gold.

## Licença

Material didático. Os dados são da FRED e seguem os [termos de uso da FRED](https://fred.stlouisfed.org/legal/).
