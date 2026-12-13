# Databricks notebook source
# MAGIC %md
# MAGIC # 04 · Silver → Gold
# MAGIC
# MAGIC | Entrada | Saída | Parâmetro |
# MAGIC |---|---|---|
# MAGIC | `{catalogo}.silver.cotacoes` | `{catalogo}.gold.cambio_diario` e `{catalogo}.gold.cambio_mensal` (recalculadas) | `catalogo` |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parâmetros
# MAGIC Catálogo por widget e nomes completos das tabelas.

# COMMAND ----------

from pyspark.sql import functions as F

dbutils.widgets.text("catalogo", "lakehouse_cotacoes")
catalogo = dbutils.widgets.get("catalogo")

TABELA_SILVER = f"{catalogo}.silver.cotacoes"
TABELA_DIARIO = f"{catalogo}.gold.cambio_diario"
TABELA_MENSAL = f"{catalogo}.gold.cambio_mensal"

if not spark.catalog.tableExists(TABELA_SILVER):
    raise Exception(f"Tabela {TABELA_SILVER} nao existe: rode o notebook 03_silver antes")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Câmbio diário (PySpark)
# MAGIC `pivot` das duas séries; ficam só os dias com as duas cotações.

# COMMAND ----------

diario = (
    spark.table(TABELA_SILVER)
    .groupBy("data")
    .pivot("serie", ["DEXBZUS", "DEXUSEU"])
    .agg(F.first("valor"))
    .withColumnRenamed("DEXBZUS", "dolar_em_reais")
    .withColumnRenamed("DEXUSEU", "euro_em_dolares")
    .filter(F.col("dolar_em_reais").isNotNull() & F.col("euro_em_dolares").isNotNull())
    .withColumn(
        "euro_em_reais",
        F.round(F.col("dolar_em_reais") * F.col("euro_em_dolares"), 4).cast("DECIMAL(10,4)"),
    )
    .select("data", "dolar_em_reais", "euro_em_dolares", "euro_em_reais")
)

(
    diario.write.mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(TABELA_DIARIO)
)

spark.sql(
    f"COMMENT ON TABLE {TABELA_DIARIO} IS "
    "'Cambio diario: dolar e euro em reais e euro em dolares, so dias com as duas cotacoes'"
)

print(f"Dias em {TABELA_DIARIO}: {spark.table(TABELA_DIARIO).count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Câmbio mensal (SQL)
# MAGIC Dólar e euro em reais em formato longo, agregados por mês.

# COMMAND ----------

spark.sql(f"""
CREATE OR REPLACE TABLE {TABELA_MENSAL}
COMMENT 'Cambio mensal em reais por moeda: dias, media, minimo, maximo, primeiro, ultimo e variacao no mes'
AS
WITH longo AS (
  SELECT data, 'Dólar' AS moeda, dolar_em_reais AS valor FROM {TABELA_DIARIO}
  UNION ALL
  SELECT data, 'Euro' AS moeda, euro_em_reais AS valor FROM {TABELA_DIARIO}
),
mensal AS (
  SELECT
    CAST(date_trunc('MONTH', data) AS DATE) AS mes,
    moeda,
    count(*)                                AS dias,
    CAST(round(avg(valor), 4) AS DECIMAL(10,4)) AS media,
    min(valor)                              AS minimo,
    max(valor)                              AS maximo,
    min_by(valor, data)                     AS primeiro,
    max_by(valor, data)                     AS ultimo
  FROM longo
  GROUP BY 1, 2
)
SELECT
  *,
  round((ultimo / primeiro - 1) * 100, 2) AS variacao_pct
FROM mensal
""")

print(f"Linhas em {TABELA_MENSAL}: {spark.table(TABELA_MENSAL).count()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Seis meses mais recentes
# MAGIC Doze linhas: os dois valores (dólar e euro) de cada mês.

# COMMAND ----------

display(spark.sql(f"""
SELECT *
FROM {TABELA_MENSAL}
WHERE mes >= add_months((SELECT max(mes) FROM {TABELA_MENSAL}), -5)
ORDER BY mes DESC, moeda
"""))
