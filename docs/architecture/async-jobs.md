# Tarefas Assíncronas (Celery e Celery Beat)

O processamento em background é executado por dois processos dedicados definidos em `docker-compose.yml` e `entrypoint.sh`:

- **Celery Worker (`APP_ROLE=worker`):** executa tarefas de envio de e-mail, geração individual de planos semanais e insights.
- **Celery Beat (`APP_ROLE=beat`):** dispara os agendamentos periódicos configurados em `CELERY_BEAT_SCHEDULE` (`app/settings.py`), usando `TIME_ZONE = "America/Cuiaba"`.

## Agendamentos configurados

| Nome no Beat | Task | Cron | Descrição |
| :--- | :--- | :--- | :--- |
| `enviar-lembrete-diario-as-20h` | `task.tasks.send_daily_reminders` | `0 20 * * *` | Enfileira `process_user_reminder` para usuários ativos que ainda não têm `TaskDay` nem `DailyReminderLog` na data |
| `gerar-insights-semanais-segunda-as-06h` | `task.tasks.generate_weekly_study_insights` | `0 6 * * 1` | Calcula a semana anterior (`localdate - 1 dia`) e enfileira `generate_weekly_insight_for_user_task` por usuário |
| `gerar-planos-semanais-segunda-as-06h30` | `task.tasks.generate_weekly_plans` | `30 6 * * 1` | Enfileira `generate_weekly_plan_for_user_task` para cada usuário ativo com tópicos pendentes |

## Padrões de confiabilidade

### Fan-out por usuário
As tarefas em lote (`send_daily_reminders`, `generate_weekly_study_insights`, `generate_weekly_plans`) consultam apenas os IDs elegíveis e enfileiram uma subtask por usuário. Se a geração falhar para um usuário (por exemplo, timeout na API de IA), os demais usuários continuam sendo processados normalmente.

### Idempotência
- **Lembrete diário (`process_user_reminder`):** revalida `TaskDay` usando `_get_user_localdate(user)` (respeitando `user.profile.timezone`) e utiliza `DailyReminderLog.objects.get_or_create(user=user, date=today)`. Se o envio SMTP falhar, o log é removido antes de propagar a exceção para permitir retry.
- **Plano semanal (`generate_weekly_plan_for_user_task`):** usa `generate_weekly_plan_with_status`, que retorna `(plan, created)`. O e-mail de notificação só é enfileirado quando `created=True`, evitando duplicidade em reexecuções.

### Retries e limites de tempo
- `CELERY_TASK_SOFT_TIME_LIMIT = 120` e `CELERY_TASK_TIME_LIMIT = 180` (configuráveis via env).
- Tasks de e-mail (`app.tasks.send_email_task`, `process_user_reminder`, `send_weekly_plan_email`) fazem retry com backoff exponencial apenas para erros transitórios (`OSError`, `smtplib.SMTPException`), com `max_retries=3`.
- `generate_weekly_insight_for_user_task` faz retry automático para `(AIProviderError, OSError)`.
