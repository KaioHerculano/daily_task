# Planos de Implementacao - Daily Task

Este diretorio centraliza os planos tecnicos e roteiros de evolucao do projeto `daily_task`, organizados por estado de execucao e integrados a documentacao oficial.

## Ciclo de Vida dos Planos

- `docs/plans/backlog/`: Planos detalhados e aprovados aguardando inicio da execucao.
- `docs/plans/in_progress/`: Plano(s) atualmente em desenvolvimento no branch ativo.
- `docs/plans/completed/`: Planos ja finalizados, testados e integrados na `master`.

Ao iniciar um plano, mova o arquivo correspondente de `backlog/` para `in_progress/`. Ao concluir todos os PRs e verificacoes do plano, mova-o para `completed/`.

## Diretrizes e Regras do Projeto

- **Multiplos Commits por PR:** Commits atomicos e focados para cada etapa do PR.
- **Zero Comentarios no Codigo:** Nao escrever comentarios no codigo. Expressar intencao atraves de codigo limpo, boas praticas, nomenclatura descritiva e tipagem.
- **Sem Emojis:** Nao utilizar emojis em codigo, templates, logs, documentacao ou mensagens. Usar icones do Bootstrap (`bi-*`) e badges quando necessario.
- **Cobertura Completa de Testes:** Toda alteracao de modelo, servico, formulario, view e task deve ter testes automatizados.
- **SOLID e Clean Code:** Reaproveitar modulos ja existentes evitando duplicacoes desnecessarias e mantendo fronteiras claras de responsabilidade.
- **Consultas Otimizadas no Banco:** Usar indices e `select_related` / `prefetch_related` para evitar consultas N+1 e locks desnecessarios.
- **Commits Convencionais:** Em ingles, resumidos em uma unica linha (ex: `feat(security): ...`, `refactor(task): ...`).
- **Branches em Ingles:** Seguir o padrao de mercado (`feat/...`, `fix/...`, `refactor/...`, `docs/...`, `chore/...`) a partir da `master` atualizada.

## Indice de Planos

### Backlog

Nenhum plano no backlog no momento.

### Em Andamento (`in_progress`)

Nenhum plano em andamento no momento.

### Concluidos (`completed`)

- `01-weekly-planner.md` - Planejador Estrategico Semanal de Estudos (Weekly Notes).
- `02-security-hardening-and-input-validation.md` - Hardening de producao, configuracoes HTTP/cookies, Docker/Compose, rate limit atomico, remocao de vazamento de erros e validacao de entradas.
- `03-reliability-celery-and-ai-resilience.md` - Observabilidade e resiliencia na integracao com IA, idempotencia e fan-out no Celery/Beat, controle de concorrencia em sessoes e consistencia de timezone.
- `04-task-app-modularization-and-solid.md` - Modularizacao interna do app `task` (Passo 1), desacoplamento de `HttpRequest` na camada de servicos, aplicacao de SOLID e eliminacao de codigo duplicado/morto.
- `05-open-source-standards-ci-and-tests.md` - Alinhamento de `.env.example`, `README.md`, `Makefile`, `pyproject.toml`, lint real no CI, elevacao de cobertura, testes faltantes e `LICENSE`.
- `05-mkdocs-documentation.md` - Documentacao completa do `daily_task` com MkDocs + Material, integrando guias, arquitetura e os planos de `docs/plans/`, com validacao no CI e deploy no GitHub Pages.
- `06-weekly-study-review-page.md` - Tela de resumo semanal em texto corrido impessoal (`WeeklyStudyReview`), historico cumulativo, geracao assincrona via Celery e exportacao em PDF via `WeasyPrint`.
- `07-dashboard-layout-refinement.md` - Reorganizacao do layout do dashboard movendo `Tópicos para revisar` e `Calendário` lado a lado abaixo de `Tendência mensal`.
- `08-portfolio-landing-page.md` - Landing page interativa na rota `/` para visitantes deslogados com redirecionamento autenticado para `/dashboard/`.
- `09-design-system-unification.md` - Unificação do design system da landing page para toda a aplicação (base, navbar, autenticação, perfil e telas internas) mantendo modos Claro e Escuro.
- `10-mobile-dashboard-and-weekly-plan-layout.md` - Correção de overflow horizontal no mobile, extração de `dashboard.css`, modularização do card de Plano Semanal e criação do `GLOSSARY.md` + ADR 0001.
