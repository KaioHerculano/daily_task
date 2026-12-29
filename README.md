# Tarefas Diarias (Daily Task)

[![CI Pipeline](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml/badge.svg)](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)
![Django](https://img.shields.io/badge/Django-5.2-green?style=for-the-badge&logo=django)
![Poetry](https://img.shields.io/badge/Poetry-blueviolet?style=for-the-badge&logo=poetry)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple?style=for-the-badge&logo=bootstrap)

Aplicacao web construida com Django para acompanhar habitos e sessoes de estudo diarios, ajudando a manter consistencia, disciplina e evolucao ao longo do tempo.

---

## Funcionalidades Principais

- **Autenticacao Completa:** Cadastro, login, logout e recuperacao de senha por e-mail.
- **Dashboard Interativo:** Visualizacao clara dos dados de estudo e tempo liquido.
- **Streak (Ofensiva):** Sequencia atual e melhor sequencia de dias estudados.
- **Metas Semanais e Cronometro:** Registro de sessoes com pausas e metas de dias/horas.
- **Plano Semanal com IA (Weekly Notes):** Distribuicao semanal de topicos com fallback deterministico.
- **Notificacoes Assincronas:** Lembretes e resumos automaticos via Celery + Redis.
- **Graficos e Calendario Visual:** Frequencia semanal, tendencia mensal e dias estudados destacados.
- **Tema Claro/Escuro:** Preferencia persistida.
- **Design Responsivo:** Mobile e desktop.

---

## Screenshots

### Autenticacao

#### Cadastro
![Cadastro](screenshots/criar_sua_conta.png)

#### Login
![Login](screenshots/login.png)

#### Redefinicao de senha
![Reset](screenshots/redefinir_senha.png)

---

### Perfil
![Perfil](screenshots/meu_perfil.png)

---

### Dashboard
![Dashboard](screenshots/dashboard1.png)

---

## Tecnologias Utilizadas

- **Backend:** Python, Django 5.2, Celery, Redis
- **Frontend:** HTML, CSS, JavaScript, Bootstrap 5, Chart.js, Alpine.js, HTMX
- **Banco de Dados:** PostgreSQL
- **Infraestrutura:** Docker, Docker Compose
- **Qualidade:** Poetry, Makefile, Flake8, Black, Isort, Coverage, GitHub Actions

---

## Instalacao e Execucao

### Ambiente Local com Poetry

```bash
git clone https://github.com/KaioHerculano/daily_task
cd daily_task

cp .env.example .env
poetry install
poetry shell

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

---

## Executando com Docker

### 1. Configure o `.env`

```bash
cp .env.example .env
```

Principais variaveis para rodar com Docker Compose:

```env
SECRET_KEY="sua-secret-key"
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

POSTGRES_DB=daily_db
POSTGRES_USER=usuario_db
POSTGRES_PASSWORD=senha_forte_db
POSTGRES_HOST=daily_task_db
POSTGRES_PORT=5432

REDIS_PASSWORD=changeme
CELERY_BROKER_URL=redis://:changeme@redis:6379/0
REDIS_CACHE_URL=redis://:changeme@redis:6379/1

EMAIL_HOST=smtp.resend.com
EMAIL_PORT=587
EMAIL_HOST_USER=resend
EMAIL_HOST_PASSWORD=sua_api_key_do_resend
DEFAULT_FROM_EMAIL=Seu Nome <email@dominio.com>
BASE_URL=http://localhost:8002
CSRF_TRUSTED_ORIGINS=http://localhost:8002
```

> Importante: Utilize o Resend como provedor de e-mail. E necessario configurar uma API Key valida e verificar seu dominio.

### 2. Suba os containers

```bash
docker compose up --build
```

### 3. Acesse

http://localhost:8002

---

## Comandos uteis (Makefile)

```bash
make run
make test
make test-coverage
make lint
make format
```

---

## Roadmap

- Sistema de Conquistas / Badges
- Exportacao de relatorios em PDF
- Analytics avancado

---

## Licenca

Este projeto esta licenciado sob a licenca MIT. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## Status do Projeto

Em desenvolvimento ativo. Contribuicoes sao bem-vindas.
