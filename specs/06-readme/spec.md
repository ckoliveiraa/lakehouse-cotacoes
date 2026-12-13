# Spec 06 · README do projeto

- **Gera:** `README.md`, substituindo o README de uma frase criado no 4.2
- **Segue:** `specs/constituicao.md`
- **Depende de:** specs 01 a 05 (o README descreve o que elas geraram)
- **Vídeo:** 4.8, no VS Code, depois do bundle

## Objetivo

Ser a porta de entrada do repositório: quem nunca viu o projeto entende o que ele faz, consegue rodar sem perguntar nada a ninguém e sabe por que ele foi feito assim.

## Entradas

| O quê | Para quê |
|---|---|
| `specs/constituicao.md` e `specs/01…05` | regras das camadas, tabelas, colunas, decisões e números |
| `databricks.yml` e `resources/pipeline_cotacoes.job.yml` | nome do Job, tarefas, agenda, alvos e variável `catalogo` |
| Árvore de arquivos do repositório (`git ls-files`) | a seção "Estrutura do repositório" |

O README descreve o que existe. Se o README e uma spec discordarem, quem está errado é o README.

## Saída

`README.md` em Markdown do GitHub, em português, com estas seções e nesta ordem. Cada uma responde a uma das seis perguntas de um bom README:

| # | Seção | Pergunta | Conteúdo obrigatório |
|---|---|---|---|
| — | `# lakehouse-cotacoes` | 1 · O que é? | Uma frase: coleta diária do dólar e do euro na API da FRED, em camadas Bronze, Silver e Gold, para consulta em SQL. Uma nota curta: projeto da disciplina, roda na Databricks Free Edition (serverless) |
| 1 | `## O que ele entrega` | 2 · O que entrega? | Tabela com `gold.cambio_diario` e `gold.cambio_mensal` e para que serve cada uma. Bloco `sql` com a consulta "mês de maior alta do dólar" |
| 2 | `## Arquitetura` | 3 · Como funciona? | Diagrama **Mermaid** (`flowchart LR`): API → landing → Bronze → Silver → Gold, com a seta pontilhada da Bronze para `silver.cotacoes_quarentena`. Uma frase sobre o Job (nome, quatro tarefas, 9h de Brasília, definido em Asset Bundle). Tabela com a regra de cada camada (landing, Bronze, Silver, Gold) |
| 3 | `## Fonte de dados` | 4 · De onde vêm os dados? | FRED com link; tabela das séries `DEXBZUS` e `DEXUSEU` com link, o que é e a frequência; a fórmula euro em reais = `DEXBZUS × DEXUSEU` |
| 4 | `## Estrutura do repositório` | — | Árvore em bloco de código com um comentário curto por arquivo, igual à árvore real do repositório |
| 5 | `## Como rodar` | 5 · Como eu rodo? | Pré-requisitos (workspace com Unity Catalog, CLI autenticada, chave da FRED com link). Passo 1: criar o catálogo, o secret scope `lakehouse_cotacoes` e o segredo `fred_api_key` (comandos `bash`). Passo 2: `bundle validate`, `deploy`, `run`; o alvo `prod`; outro catálogo com `--var`. Passo 3: conferir a quarentena em SQL |
| 6 | `## Como foi construído: SDD com IA` | 6 · Por que assim? | Um parágrafo sobre Spec-Driven Development e uma tabela spec → arquivo gerado (incluindo esta spec) |
| 7 | `## Decisões de projeto` | 6 · Por que assim? | Uma linha em negrito e a explicação de cada decisão: duplicata na Bronze e uma linha por (`serie`, `data`) na Silver (retry seguro); Bronze só acrescenta; quarentena em vez de parar tudo; Silver com `MERGE` e Gold recalculada; incremental pela maior data da Bronze; dias sem cotação (`"."`) |
| 8 | `## Limitações e próximos passos` | 6 · Por que assim? | Sem retry com espera na chamada à API; revisões da FRED só captadas dentro da janela pedida; próximos passos (Lakeflow Declarative Pipelines com *expectations*, CI rodando `bundle validate`, painel sobre a Gold) |
| 9 | `## Licença` | — | Material didático; dados da FRED com link para os termos de uso |

## Requisitos

1. Frases curtas, sem história do projeto antes de dizer o que ele faz.
2. Todo comando em bloco de código com a linguagem (`bash`, `sql`), pronto para copiar e colar.
3. Nomes de tabelas, colunas, arquivos e comandos em `código`.
4. **Nada específico de uma pessoa ou workspace:** sem endereço de workspace, e-mail, nome de usuário, ID de warehouse ou chave. Quem clonar usa os próprios.
5. A chave da FRED aparece só como o nome do segredo (`fred_api_key`), com a frase dizendo que o código a lê por `dbutils.secrets.get`.
6. Links só para páginas públicas oficiais (FRED, documentação da Databricks).

## Critérios de aceite

- [ ] As seis perguntas são respondidas, na ordem da tabela acima.
- [ ] No GitHub, o diagrama Mermaid aparece desenhado (não como texto) na página da `main`.
- [ ] A árvore da seção "Estrutura do repositório" bate com `git ls-files` (o `.gitignore` pode ficar de fora).
- [ ] A consulta de exemplo, rodada no SQL Editor, devolve março de 2020 com 15,79%.
- [ ] Seguindo só o "Como rodar", num workspace novo, o `bundle run` termina com as 4 tarefas verdes.
- [ ] Uma busca por `@`, `cloud.databricks.com` e `warehouses/` no README não encontra dado pessoal ou de workspace.

## Fora do escopo

- Tutorial de Databricks, Spark ou Git: o README aponta para a documentação oficial.
- Badges, capturas de tela e changelog.
- README em inglês.

## Como gerar com IA

> Leia `specs/constituicao.md`, `specs/06-readme/spec.md`, as specs 01 a 05, o `databricks.yml` e o YAML do Job, e liste os arquivos do repositório. Gere o `README.md` com as seções e o conteúdo descritos na spec 06, nesta ordem. Não invente números, tabelas ou comandos que não estejam nesses arquivos. No fim, liste como cada critério de aceite pode ser conferido.
