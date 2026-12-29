# Plano 03: Modularizacao Interna do App Task e SOLID (Passo 1)

## Objetivo
Resolver a concentracao excessiva de responsabilidades dentro do app `task` (arquivos monoliticos `services.py`, `ai_services.py` e `views.py`) aplicando modularizacao por subpacotes internos sem mover modelos entre apps Django, preservando estabilidade de migrations e melhorando coesao, leitura e aderencia a SOLID.

## Diretrizes Aplicaveis
- Nao mover modelos de `task/models.py` para outros apps nesta etapa (zero risco ao schema/migrations).
- Manter re-exports temporarios nos modulos antigos quando necessario para transicao limpa, removendo-os apos atualizar todos os imports e testes.
- Nao utilizar emojis nem comentarios no codigo.
- Commits convencionais em ingles em uma unica linha.

## Estrutura Alvo do App `task`
```text
task/
├── ai/
│   ├── __init__.py
│   ├── providers.py
│   └── prompts/
│       ├── __init__.py
│       └── weekly_planner.py
├── services/
│   ├── __init__.py
│   ├── formatting.py
│   ├── analytics.py
│   ├── sessions.py
│   ├── catalog.py
│   ├── weekly_plan.py
│   ├── insights.py
│   └── dashboard.py
├── views/
│   ├── __init__.py
│   ├── dashboard.py
│   ├── sessions.py
│   ├── catalog.py
│   └── weekly_plan.py
├── models.py
├── forms.py
├── urls.py
├── admin.py
├── tasks.py
└── exceptions.py
```

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Subpacote `task/services/` e Desacoplamento de `HttpRequest`
- [x] Quebrar `task/services.py` em modulos coesos dentro de `task/services/`:
  - `formatting.py`: `format_duration_minutes` e `format_duration_hours` (delegando para `format_duration_minutes` para eliminar duplicacao).
  - `analytics.py`: `get_streak_data`, `get_weekly_goal_data`, `get_weekly_chart_data`, `get_weekly_net_time`, `get_calendar_data`, `get_monthly_chart_data`.
  - `weekly_plan.py`: `toggle_plan_item_status`, `get_current_week_plan`, `create_weekly_plan`, `get_weekly_plan_context`.
  - `dashboard.py`: `get_delayed_topics`, `get_latest_insight`, `get_active_subjects_with_topics`, `get_active_study_session`, `get_study_dashboard_context`, `get_completed_studies_context`.
- [x] Desacoplar `HttpRequest` de `get_calendar_data` e `get_monthly_chart_data` (passando parametros tipados `month`, `year`, `start_year`, `end_year` extraidos pela view).
- [x] Dividir `task/study_services.py` em dois modulos coesos:
  - `task/services/sessions.py`: ciclo de vida de `StudySession` (`start_session`, `pause_session`, `resume_session`, `stop_session`, `delete_active_session`), extraindo `ACTIVE_SESSION_STATUSES` e `_get_locked_active_session(user, required=True)` para eliminar repeticoes de query/lock.
  - `task/services/catalog.py`: operacoes de `Subject` e `Topic` (`delete_topic`, `delete_subject`, `complete_topic`, `update_topic`, `complete_subject`).
- [x] Extrair helper compartilhado `_require_non_empty(value, message)` para remover validacoes manuais repetidas de texto obrigatorio em sessoes e catalogo.
- [x] Atualizar todos os imports em views, tasks e testes, removendo os antigos `task/services.py` e `task/study_services.py` ao final.
- Commits sugeridos:
  - `refactor(task): split monolithic services.py into focused service modules`
  - `refactor(task): decouple HttpRequest from analytics service functions`
  - `refactor(task): split study_services into sessions and catalog services with shared helpers`

### PR 2: Separacao de `task/ai/` e Servicos de IA (SRP e Open/Closed)
- [x] Mover `task/ai_providers.py` e `task/prompts/` para `task/ai/`.
- [x] Definir `Protocol` `AIProvider` e mapa `PROVIDER_REGISTRY` em `task/ai/providers.py`, permitindo registrar novos provedores sem alterar `get_ai_provider` (Principio Aberto/Fechado).
- [x] Dividir `task/ai_services.py` em:
  - `task/services/insights.py` (Study Insights)
  - `task/services/weekly_planner.py` (orquestracao do plano semanal, reutilizacao e fallback deterministico)
- [x] Refatorar `build_deterministic_weekly_plan` em `task/services/weekly_planner.py`: extrair constantes nomeadas (`MIN_SESSION_MINUTES`, `DEFAULT_WEEKDAY_MINUTES`, `MIN_HIGH_PRIORITY_BUDGET_MINUTES`) e helpers privados (`_resolve_day_budgets`, `_build_day_items`) para eliminar aninhamento de 3 niveis e duplicacao na construcao de itens.
- [x] Evitar consulta desnecessaria de `existing_plan` em `generate_weekly_plan_with_status` quando `force_refresh=True`.
- [x] Atualizar imports em `task/views`, `task/tasks.py`, `task/management/commands/generate_insights.py` e suites de teste.
- Commits sugeridos:
  - `refactor(ai): organize providers and prompts under task/ai package with provider registry`
  - `refactor(ai): split ai_services into insights and weekly_planner services`

### PR 3: Subpacote `task/views/` e Eliminacao de Duplicacoes / Codigo Morto
- [x] Quebrar `task/views.py` em `task/views/`:
  - `dashboard.py`: `DashboardView`, `CompletedStudiesView`
  - `sessions.py`: `StartSessionView`, `PauseSessionView`, `ResumeSessionView`, `StopSessionView`, `CancelSessionView`, `TimerWidgetView`
  - `catalog.py`: `SubjectCreateView`, `SubjectDeleteView`, `SubjectCompleteView`, `TopicCreateView`, `TopicUpdateView`, `TopicDeleteView`, `TopicCompleteView`
  - `weekly_plan.py`: `WeeklyPlanGenerateView`, `WeeklyPlanItemToggleView`
- [x] Extrair helper `_wants_json(request)` em `WeeklyPlanGenerateView` para eliminar as 3 verificacoes repetidas de `XMLHttpRequest` / `Accept`.
- [x] Centralizar o envio de e-mail duplicado entre `app/tasks.py` (`send_email_task`) e `task/tasks.py` (`process_user_reminder` e `send_weekly_plan_email`) em um unico servico/helper compartilhado.
- [x] Remover o arquivo morto `task/signals.py` (duplicado de `accounts/signals.py` e nunca registrado em `task/apps.py`).
- Commits sugeridos:
  - `refactor(views): split task/views.py into domain-focused view modules`
  - `refactor(email): centralize email sending helper across celery tasks`
  - `chore(task): remove unused duplicate task/signals.py`

---

## Criterios de Verificacao
- `poetry run python manage.py test` passa integralmente sem alteracao de comportamento externo.
- `poetry run python manage.py makemigrations --check --dry-run` confirma zero alteracoes pendentes no banco.
- `flake8` / `black` / `isort` passam sem avisos.
