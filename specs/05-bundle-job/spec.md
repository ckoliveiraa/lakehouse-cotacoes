# Spec 05 · Bundle e Job

- **Gera:** `databricks.yml`, `resources/pipeline_cotacoes.job.yml` e `.gitignore`; organiza os notebooks em `src/`
- **Segue:** `specs/constituicao.md`
- **Depende de:** specs 01 a 04 (os quatro notebooks na raiz do repositório)

## Objetivo

Descrever o Job diário como código, num Databricks Asset Bundle, para implantar igual em qualquer workspace com um comando e versionar junto com os notebooks.

## Saídas

### Pasta `src/`

Criar `src/` e mover para ela os quatro notebooks da raiz (`01_ingestao_api.py`, `02_bronze.py`, `03_silver.py`, `04_gold.py`), sem mudar o conteúdo: o Git registra como renomeação e o histórico de cada arquivo continua. Os caminhos do Job apontam para `../src/`.

### `databricks.yml`

- `bundle.name`: `lakehouse_cotacoes`.
- `include`: `resources/*.yml`.
- Variável `catalogo` (padrão `lakehouse_cotacoes`), com descrição.
- Alvos:
  - `dev`: `mode: development`, `default: true` (Job com prefixo `[dev usuario]` e agenda pausada).
  - `prod`: `mode: production`, `root_path` em `/Workspace/Users/${workspace.current_user.userName}/.bundle/${bundle.name}/${bundle.target}`, permissão `CAN_MANAGE` para quem implanta.
- **Sem `host`**: o endereço vem do perfil da CLI, e o repositório pode ser público.
- Comentário no topo com os três comandos: `validate`, `deploy`, `run`.

### `resources/pipeline_cotacoes.job.yml`

| Campo | Valor |
|---|---|
| chave do recurso | `pipeline_cotacoes` |
| `name` | `pipeline_cotacoes_diario` |
| `description` | `FRED → landing → Bronze → Silver (com quarentena) → Gold` |
| `max_concurrent_runs` | 1 |
| `schedule` | `0 0 9 * * ?`, `America/Sao_Paulo` |
| `email_notifications.on_failure` | `${workspace.current_user.userName}` |
| `parameters` | `catalogo` com padrão `${var.catalogo}` |
| cluster | nenhum: as tarefas rodam em serverless |

Tarefas, em sequência por `depends_on`:

| `task_key` | Notebook | Extra |
|---|---|---|
| `ingestao_api` | `../src/01_ingestao_api.py` | `max_retries: 1`, `min_retry_interval_millis: 60000` |
| `bronze` | `../src/02_bronze.py` | |
| `silver` | `../src/03_silver.py` | |
| `gold` | `../src/04_gold.py` | |

Um comentário curto em português acima de cada bloco explicando o porquê (por exemplo, por que o retry da ingestão é seguro).

### `.gitignore`

`.databricks/`, `__pycache__/`, `*.pyc`, `.venv/`, `.vscode/`, `.idea/`, `.DS_Store`, `.env`, `*.pem`, agrupados com um comentário por grupo.

## Critérios de aceite

- [ ] `databricks bundle validate` mostra `Validation OK!` nos alvos `dev` e `prod`.
- [ ] `databricks bundle deploy` cria `[dev seu_usuario] pipeline_cotacoes_diario` com a agenda pausada.
- [ ] `databricks bundle run pipeline_cotacoes` termina com as 4 tarefas verdes (cerca de 1 min 20 s).
- [ ] Nenhum endereço de workspace, e-mail ou segredo escrito nos arquivos.
- [ ] Depois do deploy, `git status` não mostra a pasta `.databricks/`.
- [ ] No commit, os quatro notebooks aparecem como renomeados (`R`) para `src/`, sem alteração de conteúdo.

## Fora do escopo

- CI no GitHub Actions.
- Service principal para o alvo `prod`.

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/05-bundle-job/spec.md`. Mova os quatro notebooks da raiz para `src/` e gere `databricks.yml`, `resources/pipeline_cotacoes.job.yml` e `.gitignore` exatamente como descritos. Não invente campos fora da spec. No fim, diga quais comandos conferem cada critério de aceite.
