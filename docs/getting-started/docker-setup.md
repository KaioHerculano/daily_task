# Execução com Docker

O ambiente containerizado sobe toda a stack da aplicação via `docker-compose.yml`, sem exigir instalação local de Python, PostgreSQL ou Redis.

## Serviços configurados

| Serviço | Imagem / Build | Função | Exposição |
| :--- | :--- | :--- | :--- |
| `daily_task_web` | `Dockerfile` (`APP_ROLE=web`) | Migrations, `collectstatic` e Gunicorn | `8002:8002` |
| `daily_task_db` | `postgres:15` | Banco de dados PostgreSQL | `127.0.0.1:5432:5432` |
| `redis` | `redis:7-alpine` | Broker Celery e cache de rate limit (`--requirepass`) | Apenas rede interna Docker |
| `celery` | `Dockerfile` (`APP_ROLE=worker`) | Worker assíncrono (`--concurrency=10`) | Interna |
| `celery-beat` | `Dockerfile` (`APP_ROLE=beat`) | Agendador periódico (20:00 e segundas-feiras) | Interna |

!!! note "Segurança do container e rede"
    - O container da aplicação roda como usuário não-root (`appuser`).
    - O PostgreSQL fica vinculado apenas a `127.0.0.1:5432` no host.
    - O Redis não expõe porta pública no host e exige senha configurada via `REDIS_PASSWORD`.

## Passo a passo

1. Copie o arquivo de exemplo de variáveis de ambiente:

```bash
cp .env.example .env
```

2. Verifique no `.env` os valores padrão para Docker Compose:

```env
POSTGRES_HOST=daily_task_db
POSTGRES_PORT=5432
REDIS_PASSWORD=changeme
CELERY_BROKER_URL=redis://:changeme@redis:6379/0
REDIS_CACHE_URL=redis://:changeme@redis:6379/1
BASE_URL=http://localhost:8002
CSRF_TRUSTED_ORIGINS=http://localhost:8002
```

3. Suba os containers:

```bash
docker compose up --build
```

4. Acesse a aplicação em `http://localhost:8002`.

## Comandos úteis no Docker

Criar superusuário dentro do container web:

```bash
docker compose exec daily_task_web python manage.py createsuperuser
```

Acompanhar logs do worker Celery:

```bash
docker compose logs -f celery celery-beat
```
