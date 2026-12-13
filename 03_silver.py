# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Bronze → Silver
# MAGIC
# MAGIC | Entrada | Saída | Parâmetro |
# MAGIC |---|---|---|
# MAGIC | `{catalogo}.bronze.fred_series` | `{catalogo}.silver.cotacoes` (MERGE) e `{catalogo}.silver.cotacoes_quarentena` (overwrite) | `catalogo` |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parâmetros
# MAGIC Catálogo por widget, faixas aceitas por série e descrição de cada moeda.

# COMMAND ----------

from decimal import Decimal

from pyspark.sql import Window
from pyspark.sql import functions as F

dbutils.widgets.text("catalogo", "lakehouse_cotacoes")
catalogo = dbutils.widgets.get("catalogo")

# Faixa aceita (inclusive) para o valor de cada série
FAIXAS = {
    "DEXBZUS": (Decimal("2"), Decimal("10")),
    "DEXUSEU": (Decimal("0.8"), Decimal("1.8")),
}

MOEDAS = {
    "DEXBZUS": "Dólar em reais (BRL por USD)",
    "DEXUSEU": "Euro em dólares (USD por EUR)",
}

TABELA_BRONZE = f"{catalogo}.bronze.fred_series"
TABELA_SILVER = f"{catalogo}.silver.cotacoes"
TABELA_QUARENTENA = f"{catalogo}.silver.cotacoes_quarentena"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Tabela Silver
# MAGIC Criada se não existir, com comentários e `CLUSTER BY`; constraint só se ainda faltar.

# COMMAND ----------

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {TABELA_SILVER} (
  serie          STRING        NOT NULL COMMENT 'Codigo da serie na FRED (DEXBZUS ou DEXUSEU)',
  moeda          STRING        NOT NULL COMMENT 'Descricao da cotacao',
  data           DATE          NOT NULL COMMENT 'Dia da cotacao',
  valor          DECIMAL(10,4) NOT NULL COMMENT 'Valor da cotacao no dia',
  _ingestion_ts  TIMESTAMP              COMMENT 'Momento da leitura na Bronze da copia escolhida',
  _atualizado_em TIMESTAMP              COMMENT 'Momento da gravacao na Silver'
)
COMMENT 'Cotacoes diarias da FRED tipadas e conferidas, uma linha por (serie, data)'
CLUSTER BY (serie, data)
""")

propriedades = {
    linha["key"] for linha in spark.sql(f"SHOW TBLPROPERTIES {TABELA_SILVER}").collect()
}
if "delta.constraints.valor_positivo" not in propriedades:
    spark.sql(f"ALTER TABLE {TABELA_SILVER} ADD CONSTRAINT valor_positivo CHECK (valor > 0)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Leitura e tipagem
# MAGIC Descarta `"."` (dia sem cotação) e tipa com `try_cast`: o que não converte vira nulo.

# COMMAND ----------

if not spark.catalog.tableExists(TABELA_BRONZE):
    raise Exception(f"Tabela {TABELA_BRONZE} nao existe: rode o notebook 02_bronze antes")

tipada = (
    spark.table(TABELA_BRONZE)
    .filter(~F.col("valor").eqNullSafe("."))
    .withColumn("data_tipada", F.expr("try_cast(data AS DATE)"))
    .withColumn("valor_tipado", F.expr("try_cast(valor AS DECIMAL(10,4))"))
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conferência linha a linha
# MAGIC A primeira regra violada vira o `_motivo`; linha sem motivo está aprovada.

# COMMAND ----------

fora_da_faixa = F.lit(False)
for serie, (minimo, maximo) in FAIXAS.items():
    fora_da_faixa = fora_da_faixa | (
        (F.col("serie") == serie)
        & ~F.col("valor_tipado").between(F.lit(minimo), F.lit(maximo))
    )

conferida = tipada.withColumn(
    "_motivo",
    F.when(~F.col("serie").isin(list(MOEDAS)) | F.col("serie").isNull(), "série desconhecida")
    .when(F.col("data_tipada").isNull(), "data inválida")
    .when(F.col("valor_tipado").isNull(), "valor não numérico")
    .when(fora_da_faixa, "valor fora da faixa"),
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Quarentena
# MAGIC Linhas reprovadas, com o texto original da Bronze, sobrescritas a cada execução.

# COMMAND ----------

quarentena = conferida.filter(F.col("_motivo").isNotNull()).select(
    "serie",
    "data",
    "valor",
    "_motivo",
    "_source_file",
    "_ingestion_ts",
    F.current_timestamp().alias("_quarentena_em"),
)

(
    quarentena.write.mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(TABELA_QUARENTENA)
)

quarentena_gravada = spark.table(TABELA_QUARENTENA)
print(f"Linhas em quarentena: {quarentena_gravada.count()}")
display(quarentena_gravada.groupBy("serie", "_motivo").count().orderBy("serie", "_motivo"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Deduplicação
# MAGIC Uma linha por (`serie`, `data`): fica a cópia mais recente da Bronze.

# COMMAND ----------

aprovadas = conferida.filter(F.col("_motivo").isNull())

janela = Window.partitionBy("serie", "data_tipada").orderBy(
    F.col("_ingestion_ts").desc(), F.col("_source_file").desc()
)

mapa_moedas = F.create_map(*[F.lit(x) for par in MOEDAS.items() for x in par])

unicas = (
    aprovadas
    .withColumn("_ordem", F.row_number().over(janela))
    .filter(F.col("_ordem") == 1)
    .select(
        "serie",
        mapa_moedas[F.col("serie")].alias("moeda"),
        F.col("data_tipada").alias("data"),
        F.col("valor_tipado").alias("valor"),
        "_ingestion_ts",
    )
)

contagem_validas = aprovadas.groupBy("serie").agg(F.count("*").alias("linhas_bronze_validas"))
contagem_unicas = unicas.groupBy("serie").agg(F.count("*").alias("linhas_unicas"))
display(
    contagem_validas.join(contagem_unicas, "serie", "left")
    .fillna(0, subset=["linhas_unicas"])
    .withColumn("duplicatas_removidas", F.col("linhas_bronze_validas") - F.col("linhas_unicas"))
    .orderBy("serie")
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## MERGE na Silver
# MAGIC Por (`serie`, `data`): atualiza só se o valor mudou e insere o que falta.

# COMMAND ----------

unicas.createOrReplaceTempView("cotacoes_novas")

resultado_merge = spark.sql(f"""
MERGE INTO {TABELA_SILVER} AS alvo
USING cotacoes_novas AS origem
ON alvo.serie = origem.serie AND alvo.data = origem.data
WHEN MATCHED AND alvo.valor <> origem.valor THEN UPDATE SET
  alvo.moeda          = origem.moeda,
  alvo.valor          = origem.valor,
  alvo._ingestion_ts  = origem._ingestion_ts,
  alvo._atualizado_em = current_timestamp()
WHEN NOT MATCHED THEN INSERT (serie, moeda, data, valor, _ingestion_ts, _atualizado_em)
  VALUES (origem.serie, origem.moeda, origem.data, origem.valor, origem._ingestion_ts, current_timestamp())
""")

display(resultado_merge)
