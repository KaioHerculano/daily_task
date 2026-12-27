# Plano 02: Confiabilidade, Resiliencia de IA e Tasks Celery

## Objetivo
Eliminar falhas silenciosas na camada de IA, garantir idempotencia, isolamento de falhas e respeito ao fuso horario nas tasks do Celery/Celery Beat, corrigir race conditions no controle de sessoes de estudo e padronizar o uso de datas com timezone.

## Diretrizes Aplicaveis
- Nao utilizar emojis em codigo, logs, templates ou documentacao.
- Nao escrever comentarios no codigo; usar nomenclatura descritiva e tipagem.
- Toda alteracao deve possuir testes automatizados correspondentes.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `app/settings.py`
- `task/ai_providers.py`
- `task/ai_services.py`
- `task/tasks.py`
- `task/study_services.py`
- `task/services.py`
- `task/forms.py`
- `task/test/test_tasks.py`
- `task/test/test_ai_insights.py`
- `task/test/test_weekly_planner_ai.py`
- `task/test/test_study_services.py`

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Observabilidade e Validacao na Camada de IA
- [ ] Substituir `except Exception: return None` em `try_generate_with_ai` (`task/ai_services.py`) por captura especifica de `(AIProviderError, ValueError)` com registro via `logger.warning(...)` ou `logger.exception(...)` antes de acionar o fallback deterministico.
- [ ] Tratar respostas com blocos markdown (` ```json ... ``` `) em `OpenRouterProvider.generate_json` (`task/ai_providers.py`) antes do `json.loads`.
- [ ] Validar o payload retornado em `generate_weekly_insight_for_user` (`task/ai_services.py`), garantindo que `insight_data` seja um `dict` e que os campos (`summary`, `strengths`, `risks`, `next_actions`) sejam convertidos/validados com seguranca contra `None` antes de chamar `StudyInsight.objects.update_or_create`.
- [ ] Adicionar testes cobrindo log de falha da IA, resposta com markdown fence e payload parcial/nulo no insight.
- Commits sugeridos:
  - `fix(ai): log AI provider failures instead of swallowing exceptions silently`
  - `fix(ai): sanitize markdown fences and validate insight response schema`
  - `test(ai): add resilience tests for malformed and null AI payloads`

### PR 2: Idempotencia, Fan-out e Timezone no Celery / Celery Beat
- [ ] Configurar `CELERY_TASK_SOFT_TIME_LIMIT` e `CELERY_TASK_TIME_LIMIT` em `app/settings.py` e restringir `autoretry_for` nas tasks de e-mail (`app/tasks.py`, `task/tasks.py`) para erros transitorios de rede/SMTP (`OSError`, `SMTPException`, `ConnectionError`, `TimeoutError`) em vez de `Exception` generica.
- [ ] Refatorar `generate_weekly_plan_with_ai` (`task/ai_services.py`) ou criar helper dedicado para sinalizar claramente quando um plano foi recem-criado versus reutilizado (`existing_plan`), evitando que `generate_weekly_plans` envie e-mails duplicados em reexecucoes.
- [ ] Refatorar `generate_weekly_plans` e `generate_weekly_study_insights` (`task/tasks.py`) para realizar fan-out em subtasks por usuario (ex.: `generate_weekly_plan_for_user_task.delay(user.id)` e `generate_weekly_insight_for_user_task.delay(user.id)`), garantindo isolamento de falhas, retries individuais e uso de `.select_related("profile")` para eliminar queries N+1.
- [ ] Em `process_user_reminder` (`task/tasks.py`), revalidar se o usuario ja registrou `TaskDay` no dia atual antes de enviar o e-mail e calcular a data local respeitando `user.profile.timezone` (quando valido).
- [ ] Atualizar e expandir `task/test/test_tasks.py` cobrindo idempotencia, fan-out e ausencia de N+1.
- Commits sugeridos:
  - `fix(celery): add task time limits and narrow email retry exceptions`
  - `fix(celery): make weekly plan and insight tasks idempotent with per-user fan-out`
  - `fix(celery): respect user timezone and revalidate TaskDay in reminder task`
  - `test(celery): add unit tests for task idempotency and fan-out`

### PR 3: Controle de Concorrencia em Sessoes e Consistencia de Datas
- [ ] Envolver `start_session`, `pause_session` e `resume_session` (`task/study_services.py`) em `transaction.atomic()` com `select_for_update()` (alinhado ao padrao ja usado em `stop_session` e `delete_active_session`).
- [ ] Avaliar e adicionar `UniqueConstraint` parcial em `StudySession` (`task/models.py`) garantindo no banco apenas uma sessao com `status__in=[IN_PROGRESS, PAUSED]` por usuario.
- [ ] Padronizar `timezone.localdate()` no lugar de `date.today()` em `task/forms.py` (`TaskDayForm.clean_date`) e `task/services.py` (`get_weekly_chart_data`, `get_calendar_data`, `get_monthly_chart_data`).
- [ ] Corrigir `build_weekly_study_payload` (`task/ai_services.py`) para utilizar `timezone.localtime(session.start_time).date().isoformat()`.
- [ ] Adicionar testes de concorrencia/transicao de estado e consistencia de timezone perto da virada do dia UTC.
- Commits sugeridos:
  - `fix(sessions): guard start, pause, and resume with atomic transactions and row locks`
  - `fix(timezone): replace naive date.today with timezone.localdate across services and forms`
  - `test(sessions): add tests for state locking and timezone-aware date boundaries`

---

## Criterios de Verificacao
- `poetry run python manage.py test` passa integralmente.
- Reexecutar `generate_weekly_plans` na mesma semana nao dispara e-mails duplicados.
- Falha para um usuario durante geracao de insights nao interrompe o processamento dos demais usuarios.
- Datas entre 20h e 23h59 em `America/Cuiaba` permanecem consistentes entre formularios, streak e calendario.
