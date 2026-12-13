# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · API FRED → landing
# MAGIC
# MAGIC | Entrada | Saída | Parâmetro |
# MAGIC |---|---|---|
# MAGIC | API FRED (`DEXBZUS`, `DEXUSEU`) e última data em `bronze.fred_series` | `/Volumes/{catalogo}/bronze/landing/fred/{serie}/{serie}_{AAAAMMDD_HHMMSS}.json` | `catalogo` |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parâmetros
# MAGIC Catálogo por widget; séries e data inicial definidas pela constituição.

# COMMAND ----------

import json
import os
from datetime import date, datetime, timedelta

import requests

dbutils.widgets.text("catalogo", "lakehouse_cotacoes")
catalogo = dbutils.widgets.get("catalogo")

SERIES = ["DEXBZUS", "DEXUSEU"]
DATA_INICIAL = date(2016, 1, 1)
URL_FRED = "https://api.stlouisfed.org/fred/series/observations"
TABELA_BRONZE = f"{catalogo}.bronze.fred_series"
PASTA_LANDING = f"/Volumes/{catalogo}/bronze/landing/fred"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Schemas e Volume
# MAGIC Cria `bronze`, `silver`, `gold` e o Volume `bronze.landing`, se não existirem.

# COMMAND ----------

for schema in ["bronze", "silver", "gold"]:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalogo}.{schema}")

spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalogo}.bronze.landing")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Funções
# MAGIC Última data na Bronze, chamada à API e gravação do texto bruto na landing.

# COMMAND ----------

def ultima_data(serie):
    """Maior data já carregada na Bronze para a série, ou None se não houver."""
    if not spark.catalog.tableExists(TABELA_BRONZE):
        return None
    linha = spark.sql(
        f"SELECT max(data) AS ultima FROM {TABELA_BRONZE} WHERE serie = '{serie}'"
    ).first()
    if linha is None or linha["ultima"] is None:
        return None
    return date.fromisoformat(linha["ultima"])


def buscar_serie(serie, inicio):
    """Chama a API da FRED a partir de `inicio` e devolve o texto exato da resposta."""
    chave = dbutils.secrets.get(scope="lakehouse_cotacoes", key="fred_api_key")
    resposta = requests.get(
        URL_FRED,
        params={
            "series_id": serie,
            "api_key": chave,
            "file_type": "json",
            "observation_start": inicio.isoformat(),
        },
        timeout=30,
    )
    if resposta.status_code != 200:
        raise Exception(
            f"FRED respondeu status {resposta.status_code} para a serie {serie}: "
            f"{resposta.text[:300]}"
        )
    return resposta.text


def gravar_na_landing(serie, texto):
    """Grava o texto da resposta num arquivo novo, com data e hora no nome."""
    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S")
    pasta = f"{PASTA_LANDING}/{serie}"
    os.makedirs(pasta, exist_ok=True)
    arquivo = f"{pasta}/{serie}_{carimbo}.json"
    if os.path.exists(arquivo):
        raise Exception(f"Arquivo {arquivo} ja existe: a carga nao pode sobrescrever outra")
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(texto)
    return arquivo

# COMMAND ----------

# MAGIC %md
# MAGIC ## Ingestão
# MAGIC Para cada série, pede só os dias após a última data da Bronze e grava se vier algo.

# COMMAND ----------

resumo = []

for serie in SERIES:
    ultima = ultima_data(serie)
    inicio = ultima + timedelta(days=1) if ultima else DATA_INICIAL

    # Início no futuro: não há dia novo possível (a FRED recusaria o pedido)
    if inicio > date.today():
        resumo.append((serie, inicio.isoformat(), 0, None))
        continue

    texto = buscar_serie(serie, inicio)
    dias_recebidos = len(json.loads(texto).get("observations", []))

    arquivo = gravar_na_landing(serie, texto) if dias_recebidos > 0 else None
    resumo.append((serie, inicio.isoformat(), dias_recebidos, arquivo))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Resumo
# MAGIC Uma linha por série: de onde pediu, quantos dias vieram e o arquivo gravado.

# COMMAND ----------

display(
    spark.createDataFrame(
        resumo,
        "serie STRING, pedido_desde STRING, dias_recebidos INT, arquivo STRING",
    )
)
