# Variáveis de Ambiente

Todas as configurações sensíveis e dependentes de ambiente são carregadas em `app/settings.py` via `python-decouple`.

## Django e Segurança

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `SECRET_KEY` | Sim | — | Chave secreta criptográfica do Django |
| `DEBUG` | Não | `False` | Ativa modo de depuração; quando `False`, ativa hardening HTTPS, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` e HSTS |
| `ALLOWED_HOSTS` | Não | `127.0.0.1,localhost` | Lista de hosts permitidos separados por vírgula |
| `CSRF_TRUSTED_ORIGINS` | Não | `""` | Origens confiáveis para CSRF (normalizadas para `https://` se não tiverem esquema) |
| `ADMIN_URL` | Não | `admin/` | Prefixo da rota administrativa do Django Admin |
| `SECURE_SSL_REDIRECT` | Não | `True` (quando `DEBUG=False`) | Redireciona requisições HTTP para HTTPS em produção |
| `BASE_URL` | Não | `http://127.0.0.1:8000` | URL base utilizada nos links dos e-mails e como fallback de `AI_SITE_URL` |

## Banco de Dados (PostgreSQL)

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `POSTGRES_DB` | Sim | — | Nome do banco PostgreSQL |
| `POSTGRES_USER` | Sim | — | Usuário de acesso ao banco |
| `POSTGRES_PASSWORD` | Sim | — | Senha do banco |
| `POSTGRES_HOST` | Sim | — | Host do banco (`daily_task_db` no Docker Compose, `127.0.0.1` local) |
| `POSTGRES_PORT` | Não | `5432` | Porta de conexão do PostgreSQL |

## Redis e Celery

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `REDIS_PASSWORD` | Sim (Docker) | `changeme` | Senha exigida pelo serviço `redis` no `docker-compose.yml` |
| `CELERY_BROKER_URL` | Não | `redis://redis:6379/0` | URL do broker Redis usado pelo Celery |
| `REDIS_CACHE_URL` | Não | `""` | URL do Redis para `CACHES`; se vazia, utiliza `LocMemCache` |
| `CELERY_TASK_SOFT_TIME_LIMIT` | Não | `120` | Limite suave (em segundos) para execução de cada task |
| `CELERY_TASK_TIME_LIMIT` | Não | `180` | Limite rígido (em segundos) para encerramento forçado da task |

## E-mail (SMTP / Resend)

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `EMAIL_HOST` | Não | `smtp.resend.com` | Servidor SMTP |
| `EMAIL_PORT` | Não | `587` | Porta SMTP com TLS |
| `EMAIL_HOST_USER` | Não | `resend` | Usuário SMTP |
| `EMAIL_HOST_PASSWORD` | Sim | — | API Key do Resend (ou senha SMTP) |
| `DEFAULT_FROM_EMAIL` | Sim | — | Remetente padrão dos e-mails transacionais |

## Inteligência Artificial (OpenRouter)

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :--- | :--- | :--- |
| `AI_PROVIDER` | Não | `""` | Provedor de IA ativo (ex.: `openrouter`) |
| `AI_MODEL` | Não | `""` | Identificador do modelo no OpenRouter |
| `AI_APP_NAME` | Não | `""` | Nome enviado no header `X-Title` |
| `AI_SITE_URL` | Não | `BASE_URL` | URL enviada no header `HTTP-Referer` |
| `AI_REQUEST_TIMEOUT` | Não | `30` | Timeout (em segundos) para chamadas HTTP ao provedor |
| `OPENROUTER_API_KEY` | Não | `""` | Chave da API do OpenRouter |
| `OPENROUTER_API_URL` | Não | `""` | Endpoint de completions (ex.: `https://openrouter.ai/api/v1/chat/completions`) |

!!! tip "Fallback sem IA"
    Se as variáveis de IA não estiverem preenchidas ou a API falhar, o planejador semanal continua funcionando normalmente usando o gerador determinístico.
