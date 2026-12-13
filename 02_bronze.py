# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Landing → Bronze
# MAGIC
# MAGIC | Entrada | Saída | Parâmetro |
# MAGIC |---|---|---|
# MAGIC | `/Volumes/{catalogo}/bronze/landing/fred/{serie}/*.json` | `{catalogo}.bronze.fred_series` (só acrescenta) | `catalogo` |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parâmetros
# MAGIC Catálogo por widget; caminhos de origem, schema e checkpoint derivados dele.

# COMMAND ----------

from pyspark.sql import functions as F

dbutils.widgets.text("catalogo", "lakehouse_cotacoes")
catalogo = dbutils.widgets.get("catalogo")

TABELA_BRONZE = f"{catalogo}.bronze.fred_series"
PASTA_ORIGEM = f"/Volumes/{catalogo}/bronze/landing/fred"
PASTA_CONTROLE = f"/Volumes/{catalogo}/bronze/landing/_controle/fred_series"
PASTA_SCHEMA = f"{PASTA_CONTROLE}/schema"
PASTA_CHECKPOINT = f"{PASTA_CONTROLE}/checkpoint"

SCHEMA_OBSERVATIONS = (
    "observations ARRAY<STRUCT<date: STRING, realtime_start: STRING, "
    "realtime_end: STRING, value: STRING>>"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Linhas antes
# MAGIC A tabela pode ainda não existir na primeira execução.

# COMMAND ----------

def contar_linhas():
    if not spark.catalog.tableExists(TABELA_BRONZE):
        return 0
    return spark.table(TABELA_BRONZE).count()

linhas_antes = contar_linhas()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Leitura com Auto Loader
# MAGIC Só arquivos novos; `observations` forçado como texto (tipar é papel da Silver).

# COMMAND ----------

leitura = (
    spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("multiLine", "true")
    .option("cloudFiles.schemaLocation", PASTA_SCHEMA)
    .option("cloudFiles.schemaHints", SCHEMA_OBSERVATIONS)
    .load(PASTA_ORIGEM)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Uma linha por dia
# MAGIC `explode` de `observations`, série tirada da pasta e metadados de origem.

# COMMAND ----------

bronze = (
    leitura
    .select(
        F.regexp_extract(F.col("_metadata.file_path"), r"/fred/([^/]+)/", 1).alias("serie"),
        F.explode("observations").alias("obs"),
        F.col("_metadata.file_path").alias("_source_file"),
    )
    .select(
        "serie",
        F.col("obs.date").alias("data"),
        F.col("obs.value").alias("valor"),
        "_source_file",
        F.current_timestamp().alias("_ingestion_ts"),
    )
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Gravação na Bronze
# MAGIC Processa o que há de novo, acrescenta e termina (`availableNow`).

# COMMAND ----------

consulta = (
    bronze.writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", PASTA_CHECKPOINT)
    .trigger(availableNow=True)
    .toTable(TABELA_BRONZE)
)
consulta.awaitTermination()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Resumo
# MAGIC Linhas antes, depois e acrescentadas nesta execução.

# COMMAND ----------

linhas_depois = contar_linhas()

display(
    spark.createDataFrame(
        [(linhas_antes, linhas_depois, linhas_depois - linhas_antes)],
        "linhas_antes LONG, linhas_depois LONG, linhas_novas LONG",
    )
)
