# Guia de Testes

O projeto utiliza o test runner nativo do Django integrado ao `coverage` para garantir qualidade e cobertura mínima de código.

## Executando os testes

Os comandos principais estão definidos no `Makefile`:

```bash
make test
```

Para rodar a suíte completa com relatório de cobertura (mínimo exigido pelo `Makefile`: `MIN_COVERAGE = 80`):

```bash
make test-coverage
```

O comando `make test-coverage` executa `poetry run coverage run manage.py test` seguido de `poetry run coverage report -m --fail-under=80`.

## Organização das suítes

Os testes são organizados por app em diretórios `test/`:

- `accounts/test/`: autenticação (`test_auth.py`) e perfil de usuário (`test_profile.py`).
- `app/test/`: tasks globais e configurações de agendamento (`test_tasks.py`).
- `task/test/`: modelos, formulários, admin, serviços de estudo, analytics do dashboard, views, integração do dashboard, planejador semanal, insights de IA, tasks Celery e migrações.
- `utils/test/`: utilitários de segurança (`test_security.py`) e envio de e-mail (`test_email.py`).

## Isolamento de integrações externas

Testes automatizados não devem depender de chamadas reais a APIs externas ou envio real de mensagens:

- **Provedor de IA (OpenRouter):** mockar as chamadas HTTP do provedor em `task/test/test_weekly_planner_ai.py` e `task/test/test_ai_insights.py` para validar parsing JSON, tratamento de falhas e fallback determinístico.
- **Envio de e-mails (Resend):** utilizar mocks ou o backend de teste do Django para validar disparo, destinatários e conteúdo sem enviar e-mails reais.
- **Celery e Celery Beat:** testar tasks diretamente com mocks de despacho assíncrono e cenários de idempotência para evitar duplicidade de lembretes, insights ou planos.

## Execução no CI

No pipeline definido em `.github/workflows/ci.yml`, os testes rodam contra serviços temporários em contêineres:

- **PostgreSQL 15** (`postgres:15`)
- **Redis 7** (`redis:7-alpine`)

O CI valida obrigatoriamente `make lint`, `make test-coverage` e `make docs-build` em cada Pull Request aberto para `main` ou `master`.
