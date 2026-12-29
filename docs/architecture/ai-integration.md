# Integração com Inteligência Artificial

A camada de IA fica isolada em `task/ai/` e é consumida pelos serviços `task/services/weekly_planner.py` e `task/services/insights.py`.

## Provedores e extensibilidade (`task/ai/providers.py`)

- **`AIProvider` (`Protocol`):** define o contrato `generate_json(self, messages: list[dict]) -> dict`.
- **`PROVIDER_REGISTRY`:** dicionário que mapeia o nome configurado em `AI_PROVIDER` para sua fábrica (atualmente `"openrouter": _build_openrouter_provider`), permitindo adicionar novos provedores sem alterar `get_ai_provider()`.
- **`OpenRouterProvider`:** envia requisições `POST` com `response_format={"type": "json_object"}` e timeout configurável (`AI_REQUEST_TIMEOUT`). Antes do `json.loads`, `_strip_markdown_json_fence` remove eventuais blocos ```` ```json ... ``` ```` retornados pelo modelo usando a regex compilada `MARKDOWN_FENCE_PATTERN`.

## Planejador Semanal (`Weekly Notes`)

```mermaid
flowchart TD
    Start["generate_weekly_plan_with_status(user, week_start, force_refresh)"] --> HasTopics{"Tem tópicos pendentes?"}
    HasTopics -- Não --> NoneReturn["Retorna (None, False)"]
    HasTopics -- Sim --> CheckExisting{"not force_refresh e plano já existe?"}
    CheckExisting -- Sim --> ExistingReturn["Retorna (existing_plan, False)"]
    CheckExisting -- Não --> CheckReuse{"Semana anterior tem os mesmos tópicos?"}
    CheckReuse -- Sim --> Replicate["Replica grade resetando is_completed -> (plan, True)"]
    CheckReuse -- Não --> CallAI["try_generate_with_ai (OpenRouter + PlannedItemDTO)"]
    CallAI -- Sucesso --> Persist["persist_weekly_plan -> (plan, True)"]
    CallAI -- Falha / Timeout --> LogWarn["Loga warning e aciona build_deterministic_weekly_plan"]
    LogWarn --> Persist
```

### Validação estrita e proteção de custo
- **Prompt e DTO (`task/ai/prompts/weekly_planner.py`):** a resposta da IA passa por `validate_weekly_planner_response` e `PlannedItemDTO.parse`, garantindo `day_of_week` entre `0` e `6`, `duration_minutes` entre `15` e `1440`, deduplicação por `(day_of_week, topic_id)` e filtro estrito contra `valid_topic_ids` do usuário.
- **Fallback determinístico (`build_deterministic_weekly_plan`):** quando a IA falha, é registrado um `logger.warning` e o algoritmo determinístico distribui primeiro os tópicos `HIGH` em todos os dias disponíveis e preenche o tempo restante com `MEDIUM`/`LOW`.
- **Rate limit atômico:** na regeneração manual (`WeeklyPlanGenerateView`), `cache.add(f"rate_limit_weekly_plan_{user.id}", True, timeout=60)` adquire o lock no Redis antes da chamada à IA, retornando HTTP `429` em chamadas concorrentes ou repetidas dentro de 60 segundos.

## Insights Semanais (`StudyInsight`)

- `build_weekly_study_payload` consolida as sessões `COMPLETED` da semana com `net_minutes`, `objective_text`, `objective_achieved`, `objective_result`, `learning_note` e `next_step` usando `timezone.localtime()`.
- `generate_weekly_insight_for_user` valida que a resposta é um objeto JSON (`dict`) com `summary` não vazio e normaliza `strengths`, `risks` e `next_actions` (tratando `None` ou listas) antes de persistir em `StudyInsight`.
