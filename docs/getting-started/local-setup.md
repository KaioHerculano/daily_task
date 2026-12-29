# Instalação Local (Poetry)

Este guia mostra como rodar o **Daily Task** diretamente na sua máquina usando Poetry, PostgreSQL e Redis.

## Pré-requisitos

- **Python 3.11+**
- **Poetry** (gerenciador de dependências e ambiente virtual)
- **PostgreSQL 15** (ou compatível) acessível localmente
- **Redis 7** (necessário para Celery e cache de rate limit; em desenvolvimento local sem `REDIS_CACHE_URL`, o Django usa `LocMemCache` como fallback)

## Passo a passo

1. Clone o repositório e acesse a pasta do projeto:

```bash
git clone https://github.com/KaioHerculano/daily_task.git
cd daily_task
```

2. Crie o `.env` a partir do modelo:

```bash
cp .env.example .env
```

3. Ajuste os hosts no `.env` para apontar para sua máquina local:

```env
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
REDIS_CACHE_URL=redis://127.0.0.1:6379/1
BASE_URL=http://127.0.0.1:8000
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000
```

4. Instale as dependências e ative o ambiente virtual:

```bash
poetry install
poetry shell
```

5. Aplique as migrations e crie um superusuário:

```bash
python manage.py migrate
python manage.py createsuperuser
```

6. Inicie o servidor Django:

```bash
make run
```

A aplicação ficará disponível em `http://127.0.0.1:8000`.

## Executando Celery e Celery Beat localmente

Para testar lembretes diários, geração semanal de planos e envio de e-mails em background, abra dois terminais adicionais com o ambiente Poetry ativo:

```bash
celery -A app worker --loglevel=info
```

```bash
celery -A app beat --loglevel=info
```
