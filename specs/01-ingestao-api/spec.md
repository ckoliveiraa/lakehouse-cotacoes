# Spec 01 · Ingestão da API FRED → landing

- **Gera:** `01_ingestao_api.py`, na raiz do repositório (vai para `src/` no 4.7, com o bundle)
- **Segue:** `specs/constituicao.md`
- **Depende de:** secret scope `lakehouse_cotacoes` com a chave `fred_api_key`
- **Tarefa no Job:** `ingestao_api` (primeira)

## Objetivo

Trazer da API da FRED só os dias que ainda não estão na Bronze e guardar cada resposta, do jeito que chegou, como um arquivo JSON novo no Volume de landing.

## Entradas

| O quê | Detalhe |
|---|---|
| API | `GET https://api.stlouisfed.org/fred/series/observations` com `series_id`, `api_key`, `file_type=json`, `observation_start` |
| Séries | `DEXBZUS`, `DEXUSEU` |
| Última data já carregada | maior `data` por série em `{catalogo}.bronze.fred_series` (a tabela pode ainda não existir) |
| Parâmetro | `catalogo` |

## Saídas

- Um arquivo por série e por execução com dias novos: `/Volumes/{catalogo}/bronze/landing/fred/{serie}/{serie}_{AAAAMMDD_HHMMSS}.json`, com o texto exato da resposta.
- Uma tabela exibida no fim com `serie`, `pedido_desde`, `dias_recebidos`, `arquivo`.

## Requisitos

1. Criar, se não existirem, os schemas `bronze`, `silver` e `gold` e o Volume `bronze.landing`.
2. Para cada série, pedir a partir do dia seguinte à última data da Bronze; se a Bronze não existe ou não tem a série, pedir desde `2016-01-01`.
3. Ler a chave com `dbutils.secrets.get(scope="lakehouse_cotacoes", key="fred_api_key")` dentro da função que chama a API.
4. Usar `timeout=30` na chamada. Qualquer status diferente de 200 gera exceção com o status, a série e os primeiros 300 caracteres da resposta.
5. Gravar o arquivo só quando `observations` tiver pelo menos um item. Sem dia novo, nenhum arquivo.
6. A data e a hora no nome do arquivo garantem que uma carga nunca sobrescreve outra.
7. Organizar em três funções: `ultima_data(serie)`, `buscar_serie(serie, inicio)` e `gravar_na_landing(serie, texto)`.

## Critérios de aceite

- [ ] Na primeira execução (Bronze vazia), cada série pede desde `2016-01-01` e grava um arquivo.
- [ ] Rodando de novo logo depois da Bronze carregada, `dias_recebidos` é 0 e nenhum arquivo novo aparece.
- [ ] Com uma chave inválida no cofre, o notebook termina com erro mostrando o status da FRED.
- [ ] A chave não aparece em nenhuma célula, saída ou arquivo do repositório.

## Fora do escopo

- Ler o JSON ou tipar dados (papel da Bronze e da Silver).
- Retentativa com espera dentro da chamada (o Job tem `max_retries: 1`).
- Captar revisões da FRED de dias já carregados.

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/01-ingestao-api/spec.md`. Gere `01_ingestao_api.py` como notebook Databricks em formato `.py`, seguindo a constituição. Não invente requisitos fora da spec. No fim, liste como cada critério de aceite pode ser conferido.
