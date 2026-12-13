# Constituição do projeto lakehouse-cotacoes

Regras que valem para **todas** as specs e para todo código gerado a partir delas. Se uma spec contradisser este arquivo, vale este arquivo, e a spec deve ser corrigida.

## Como o projeto é construído (SDD)

1. Primeiro a spec: o **quê** e o **porquê**, com critérios de aceite que dá para conferir.
2. Depois o código, gerado por IA (Databricks Assistant, Claude, Copilot ou outra) a partir da constituição e da spec.
3. Por último a verificação: rodar e conferir cada critério de aceite. Se algo não bate, corrija **a spec** primeiro e gere de novo. O código nunca muda sozinho.

A spec é a fonte da verdade e é versionada no Git junto com o código. A IA não tem a palavra final: quem revisa e aprova a pull request é uma pessoa.

## Plataforma

- Databricks Free Edition, computação **serverless** (nenhum cluster é declarado).
- Unity Catalog: tudo dentro de um catálogo recebido por parâmetro (padrão `lakehouse_cotacoes`), nos schemas `bronze`, `silver` e `gold`.
- Tabelas Delta. Arquivos brutos em Volume (`/Volumes/{catalogo}/bronze/landing`).

## Notebooks de projeto

- Arquivo `.py` em formato de notebook: primeira linha `# Databricks notebook source`, células separadas por `# COMMAND ----------`.
- Primeira célula em markdown com o título `NN · Origem → Destino` e uma tabela de entrada, saída e parâmetro.
- Cada passo tem uma célula de markdown curta (um título e até três linhas) antes do código. Sem textos de aula, sem "Esperado:".
- O catálogo chega por widget: `dbutils.widgets.text("catalogo", "lakehouse_cotacoes")`. Nenhum outro valor de ambiente fica fixo no código.
- Nomes completos `catalogo.schema.tabela`. Nunca `USE CATALOG` ou `USE SCHEMA`.
- Roda de cima a baixo, sozinho, quantas vezes for preciso (**idempotente**): `CREATE … IF NOT EXISTS`, `MERGE` por chave ou recálculo completo.
- Erro que impede o resultado correto termina com exceção e mensagem clara (o Job fica vermelho).
- Segredos só pelo secret scope `lakehouse_cotacoes` (`dbutils.secrets.get`). Nunca no código, em widget ou no Git.
- Nomes de variáveis, colunas, comentários e mensagens em português, sem acentos nos identificadores.

## Dados

- Fonte: API da FRED, séries `DEXBZUS` (reais por dólar) e `DEXUSEU` (dólares por euro), desde `2016-01-01`.
- Bronze guarda tudo como texto e só acrescenta. Silver tipa, confere e deixa uma linha por (`serie`, `data`). Gold é derivada da Silver e recalculada.
- Valores monetários em `DECIMAL(10,4)`, nunca `DOUBLE`.

## Git

- Trabalho na branch `dev`; a `main` só recebe por pull request.
- Uma spec e o código gerado a partir dela entram no mesmo fluxo de revisão.
