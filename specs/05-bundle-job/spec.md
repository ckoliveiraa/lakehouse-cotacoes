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
    - Em produção o Job lê o código da `main` do GitHub, não dos arquivos enviados pelo deploy: ver a seção **De onde vem o código que o Job roda**, abaixo.
- **Sem `host`** e sem URL do repositório escrita: o endereço do workspace vem do perfil da CLI e o do GitHub, do `origin` do clone.
- Comentário no topo com os três comandos: `validate`, `deploy`, `run`.

### De onde vem o código que o Job roda

| Alvo | Código executado | Deploy permitido a partir de | Quando o código novo chega |
|---|---|---|---|
| `dev` | os arquivos da máquina de quem implanta, enviados pelo `bundle deploy` para `.bundle/lakehouse_cotacoes/dev` | qualquer branch | a cada `bundle deploy` |
| `prod` | a branch **`main`** do repositório no GitHub, baixada pelo Job a cada execução | só a `main` | no **merge da pull request** na `main`, sem novo deploy |

**Por quê:** a `main` só recebe código revisado em pull request. Se o prod rodasse os arquivos locais, quem implantasse da própria máquina (de uma branch qualquer ou com alterações não commitadas) poria em produção código que ninguém revisou. Com o código vindo da `main`, o que roda em produção é sempre o que está aprovado no GitHub.

Como fazer, só no alvo `prod` do `databricks.yml` (o arquivo do Job, com os caminhos `../src/…`, continua o mesmo e vale para o `dev`):

1. `git: branch: main`: a CLI recusa `bundle deploy -t prod` fora da `main`.
2. `resources.jobs.pipeline_cotacoes.git_source` com:
   - `git_url: ${bundle.git.origin_url}`: a URL vem do `origin` do clone; nenhum usuário ou endereço escrito no arquivo;
   - `git_provider: gitHub`;
   - `git_branch: main`.
3. As quatro tarefas repetidas pelo `task_key`, cada uma com `notebook_task.source: GIT` e `notebook_path` **relativo à raiz do repositório e sem extensão**: `src/01_ingestao_api`, `src/02_bronze`, `src/03_silver`, `src/04_gold`.

```yaml
  prod:
    mode: production
    git:
      branch: main
    resources:
      jobs:
        pipeline_cotacoes:
          git_source:
            git_url: ${bundle.git.origin_url}
            git_provider: gitHub
            git_branch: main
          tasks:
            - task_key: ingestao_api
              notebook_task:
                notebook_path: src/01_ingestao_api
                source: GIT
            # bronze, silver e gold: o mesmo, com src/02_bronze, src/03_silver e src/04_gold
```

Consequências:

- O deploy em prod só é necessário quando o **Job** muda (agenda, tarefas, parâmetros, alertas). Mudança só de notebook chega pelo merge.
- Antes do primeiro deploy em prod, a `main` precisa ter a pasta `src/` com os quatro notebooks.
- Repositório privado: o Job usa a credencial Git de quem é dono do Job (a conta GitHub ligada ao Databricks em *Linked accounts*). Repositório público não precisa de credencial.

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
- [ ] `databricks bundle validate -t prod -o json` mostra `git_source` com a URL do `origin` e `git_branch: main`, e as quatro tarefas com `source: GIT` e caminho `src/…` sem extensão; no `dev`, sem `git_source` e com os caminhos do workspace.
- [ ] `databricks bundle deploy -t prod` executado na branch `dev` é recusado pela CLI.
- [ ] Depois de um merge que muda só um notebook, a próxima execução do Job de prod já usa a versão nova, sem `bundle deploy`.
- [ ] `databricks bundle deploy` cria `[dev seu_usuario] pipeline_cotacoes_diario` com a agenda pausada.
- [ ] `databricks bundle run pipeline_cotacoes` termina com as 4 tarefas verdes (cerca de 1 min 20 s).
- [ ] Nenhum endereço de workspace, e-mail ou segredo escrito nos arquivos.
- [ ] Depois do deploy, `git status` não mostra a pasta `.databricks/`.
- [ ] No commit, os quatro notebooks aparecem como renomeados (`R`) para `src/`, sem alteração de conteúdo.

## Fora do escopo

- CI no GitHub Actions.
- Service principal para o alvo `prod`.

## Como gerar com IA

> Leia `specs/constituicao.md` e `specs/05-bundle-job/spec.md`. Mova os quatro notebooks da raiz para `src/` e gere `databricks.yml` (com o alvo `prod` lendo a `main` do GitHub, como na seção "De onde vem o código que o Job roda"), `resources/pipeline_cotacoes.job.yml` e `.gitignore` exatamente como descritos. Não invente campos fora da spec. No fim, diga quais comandos conferem cada critério de aceite.
