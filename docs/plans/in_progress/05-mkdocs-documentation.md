# Plano 05: Documentacao Completa com MkDocs

## Objetivo
Construir a documentacao tecnica e de produto completa do `daily_task` utilizando MkDocs com tema Material, incorporando guias de instalacao, arquitetura, modelo de dados, tarefas assincronas, integracao com IA e todos os planos de `docs/plans/` (`in_progress`, `backlog`, `completed`), com validacao automatica no CI e publicacao via GitHub Pages.

## Diretrizes Aplicaveis
- Nao utilizar emojis na documentacao (usar icones Material/Bootstrap apenas se suportados de forma limpa ou texto objetivo).
- Manter exemplos de comandos, variaveis de ambiente, portas e nomes de arquivos 100% sincronizados com o codigo real.
- Commits convencionais em ingles em uma unica linha.

## Estrutura Alvo da Documentacao
```text
mkdocs.yml
docs/
├── index.md
├── getting-started/
│   ├── local-setup.md
│   ├── docker-setup.md
│   └── environment-variables.md
├── architecture/
│   ├── overview.md
│   ├── data-model.md
│   ├── async-jobs.md
│   └── ai-integration.md
├── guides/
│   ├── development.md
│   ├── testing.md
│   ├── security.md
│   └── contributing.md
└── plans/
    ├── README.md
    ├── in_progress/
    ├── backlog/
    └── completed/
```

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Configuracao Base do MkDocs Material e Integracao com `docs/plans/`
- [ ] Adicionar `mkdocs` e `mkdocs-material` (e `pymdown-extensions`, se necessario para blocos Mermaid) ao grupo `dev` (ou grupo `docs`) no `pyproject.toml`.
- [ ] Criar `mkdocs.yml` na raiz do projeto com:
  - `site_name: Daily Task`
  - `theme: material` (paleta claro/escuro e recursos de navegacao)
  - Extensoes Markdown (`admonition`, `pymdownx.superfences` com suporte a `mermaid`, `pymdownx.tabbed`)
  - Arvore `nav:` cobrindo `Inicio`, `Primeiros Passos`, `Arquitetura`, `Guias` e `Planos` (referenciando `docs/plans/README.md`, `in_progress`, `backlog` e `completed`).
- [ ] Adicionar targets `docs-serve` (`poetry run mkdocs serve`) e `docs-build` (`poetry run mkdocs build --strict`) no `Makefile` e adicionar `site/` ao `.gitignore`.
- Commits sugeridos:
  - `chore(docs): add mkdocs and mkdocs-material dependencies`
  - `docs(mkdocs): configure mkdocs.yml and Makefile docs targets`

### PR 2: Conteudo de Primeiros Passos e Arquitetura
- [ ] Criar `docs/index.md` com visao geral do produto, funcionalidades principais e stack tecnologica.
- [ ] Criar `docs/getting-started/`:
  - `local-setup.md` (Poetry, PostgreSQL/Redis locais, migrations e execucao)
  - `docker-setup.md` (Docker Compose, servicos `web`, `worker`, `beat`, `daily_task_db`, `redis`, porta `8002`)
  - `environment-variables.md` (tabela completa de todas as variaveis usadas em `app/settings.py`)
- [ ] Criar `docs/architecture/`:
  - `overview.md` (estrutura de apps `accounts`, `task`, `app`, `utils` e camadas `views` -> `services` -> `models`)
  - `data-model.md` (diagrama ER em Mermaid cobrindo `User`, `UserProfile`, `Subject`, `Topic`, `StudySession`, `SessionPause`, `TaskDay`, `DailyReminderLog`, `StudyInsight`, `WeeklyPlan`, `WeeklyPlanItem`)
  - `async-jobs.md` (Celery Worker, Celery Beat, agendamento semanal/diario e envio de e-mails)
  - `ai-integration.md` (OpenRouter, prompts isolados, validacao JSON por DTO e fallback deterministico)
- Commits sugeridos:
  - `docs(getting-started): add local, docker, and environment variable guides`
  - `docs(architecture): add system overview, data model diagram, async jobs, and AI docs`

### PR 3: Guias de Engenharia, Validacao no CI e Deploy
- [ ] Criar `docs/guides/`:
  - `development.md` (padroes de codigo, zero comentarios, conventional commits, workflow de branches)
  - `testing.md` (como rodar testes, cobertura e mocks de IA/Celery)
  - `security.md` (praticas adotadas: mascaramento de PII, rate limiting, cookies/HTTPS, validacao de inputs)
  - `contributing.md` (ciclo de vida dos planos em `docs/plans/`, checklist de PR)
- [ ] Adicionar passo `poetry run mkdocs build --strict` ao `.github/workflows/ci.yml` para garantir que nenhum PR quebre links ou build da documentacao.
- [ ] Criar `.github/workflows/docs.yml` para publicar automaticamente no GitHub Pages em pushes na `master`.
- Commits sugeridos:
  - `docs(guides): add development, testing, security, and contributing guides`
  - `ci(docs): enforce mkdocs strict build in CI and add GitHub Pages workflow`

---

## Criterios de Verificacao
- `poetry run mkdocs build --strict` executa com zero warnings e zero links quebrados.
- Todos os planos em `docs/plans/backlog/`, `docs/plans/in_progress/` e `docs/plans/completed/` aparecem navegaveis no menu do MkDocs.
- `make docs-serve` renderiza diagramas Mermaid e secoes sem falhas visuais.
