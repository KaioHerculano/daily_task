# Plano 01: Hardening de Seguranca e Validacao de Entradas

## Objetivo
Eliminar vulnerabilidades de configuracao em producao, vazamento de stack/mensagens internas em respostas HTTP 500, exposicao de servicos internos no Docker, falhas de rate limit no endpoint de IA e ausencia de validacao de entradas identificadas na auditoria tecnica.

## Diretrizes Aplicaveis
- Nao utilizar emojis em codigo, logs, templates ou documentacao.
- Nao escrever comentarios no codigo; usar nomenclatura descritiva e tipagem.
- Toda alteracao deve possuir testes automatizados correspondentes.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `app/settings.py`
- `app/urls.py`
- `task/views.py`
- `task/services.py`
- `task/study_services.py`
- `task/models.py`
- `accounts/models.py`
- `accounts/forms.py`
- `utils/security.py`
- `Dockerfile`
- `docker-compose.yml`
- `entrypoint.sh`
- `pyproject.toml`

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Hardening de Configuracoes Django e Rota Administrativa
- [ ] Padronizar leitura de variaveis de ambiente em `app/settings.py` utilizando apenas `python-decouple` (remover `python-dotenv` e `dotenv` de `app/settings.py` e `pyproject.toml`).
- [ ] Sanitizar `ALLOWED_HOSTS` removendo espacos em branco e entradas vazias.
- [ ] Substituir `STATICFILES_STORAGE` (removido no Django 5.1+) pelo dicionario `STORAGES` apontando `staticfiles` para `whitenoise.storage.CompressedManifestStaticFilesStorage`.
- [ ] Adicionar configuracoes condicionais de seguranca quando `DEBUG` for `False` em `app/settings.py`:
  - `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
  - `SECURE_SSL_REDIRECT = True` (configuravel via env para ambientes sem TLS local)
  - `SESSION_COOKIE_SECURE = True` e `CSRF_COOKIE_SECURE = True`
  - `SECURE_HSTS_SECONDS = 31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`, `SECURE_HSTS_PRELOAD = True`
- [ ] Parametrizar a rota do Django Admin em `app/urls.py` via `settings.ADMIN_URL` (default `"admin/"` em dev, customizavel via env em producao).
- [ ] Adicionar testes de configuracao/rotas verificando o comportamento com `ADMIN_URL` customizado.
- Commits sugeridos:
  - `refactor(settings): standardize env loading and migrate staticfiles to STORAGES`
  - `feat(security): add production HTTPS and cookie hardening settings`
  - `feat(security): make django admin url configurable via environment`

### PR 2: Remocao de Vazamento de Erros e Rate Limit Atomico com Redis
- [ ] Remover o retorno bruto de `str(e)` nos blocos `except Exception` das views JSON em `task/views.py` (`StartSessionView`, `PauseSessionView`, `ResumeSessionView`, `StopSessionView`, `CancelSessionView`, `WeeklyPlanItemToggleView`).
- [ ] Registrar excecoes inesperadas com `logger.exception(...)` e retornar mensagem generica `"Erro interno do servidor."` com status `500`.
- [ ] Configurar `CACHES` em `app/settings.py` utilizando `django.core.cache.backends.redis.RedisCache` apontando para `REDIS_CACHE_URL` / `CELERY_BROKER_URL` (com fallback adequado para testes).
- [ ] Corrigir o rate limit em `WeeklyPlanGenerateView` (`task/views.py`) usando `cache.add(cache_key, True, timeout=60)` **antes** de invocar `generate_weekly_plan_with_ai`, evitando race condition em requisicoes concorrentes.
- [ ] Adicionar testes em `task/test/test_views.py` cobrindo:
  - Resposta 500 nao expoe detalhes internos da excecao.
  - Requisicoes concorrentes/repetidas em `WeeklyPlanGenerateView` recebem HTTP 429 imediatamente.
- Commits sugeridos:
  - `fix(security): prevent internal exception leakage in JSON error responses`
  - `fix(security): configure Redis cache and enforce atomic rate limit on plan generation`

### PR 3: Validacao de Entradas e Seguranca de Utilitarios
- [ ] Validar e limitar query params em `get_calendar_data` (`month` entre 1 e 12, `year` dentro do intervalo suportado) e `get_monthly_chart_data` (`start_year` e `end_year` inteiros validos com diferenca maxima de 10 anos) em `task/services.py`, aplicando fallback seguro em caso de `ValueError` ou intervalo abusivo.
- [ ] Capturar `(Topic.DoesNotExist, ValueError, TypeError)` em `start_session` (`task/study_services.py`) para retornar `InvalidTopicError` (HTTP 400) quando `topic_id` nao for um inteiro valido.
- [ ] Adicionar `RegexValidator(r"^#[0-9A-Fa-f]{6}$")` no campo `Subject.color` em `task/models.py` e gerar a migration correspondente.
- [ ] Validar `UserProfile.timezone` contra `zoneinfo.available_timezones()` no modelo/formulario em `accounts/models.py` e `accounts/forms.py`.
- [ ] Proteger `mask_email` em `utils/security.py` contra `None`, strings nao-string, parte local vazia e dominio malformado.
- [ ] Adicionar testes unitarios para todos os casos de borda acima (`utils/test/test_security.py`, `task/test/test_dashboard_analytics.py`, `task/test/test_study_services.py`, `accounts/test/test_profile.py`).
- Commits sugeridos:
  - `fix(security): validate calendar and chart query parameters against invalid inputs and DoS`
  - `fix(validation): validate topic_id, hex color format, and IANA timezone`
  - `fix(security): harden mask_email against null and malformed inputs`
  - `test(security): add unit tests for input validation and mask_email`

### PR 4: Hardening de Container e Docker Compose
- [ ] Remover exposicao publica das portas `5432:5432` (`daily_task_db`) e `6379:6379` (`redis`) no `docker-compose.yml` (ou restringir a `127.0.0.1` em arquivo override de desenvolvimento).
- [ ] Habilitar autenticacao no Redis (`--requirepass`) e atualizar `CELERY_BROKER_URL` / `REDIS_CACHE_URL` para usar senha via variaveis de ambiente.
- [ ] Criar usuario nao-root (`appuser`) no `Dockerfile`, ajustar permissoes em `/app` e atualizar `entrypoint.sh` removendo `chown -R root:root /app/media`.
- Commits sugeridos:
  - `fix(docker): restrict internal database and redis ports and enable redis auth`
  - `fix(docker): run application container as non-root user`

---

## Criterios de Verificacao
- `poetry run python manage.py test` passa 100% sem regressoes.
- `poetry run python manage.py check --deploy` executado sem erros criticos quando `DEBUG=False`.
- Requisicoes com `?start_year=1&end_year=9999` ou `?month=99` nao geram HTTP 500 nem travamento de CPU.
- Endpoints JSON retornam payload generico em falhas 500 sem expor `str(e)`.
