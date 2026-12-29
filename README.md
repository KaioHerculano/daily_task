# Daily Task (Tarefas Diarias)

[![CI Pipeline](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml/badge.svg)](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)
![Django](https://img.shields.io/badge/Django-5.2-green?style=for-the-badge&logo=django)
![Poetry](https://img.shields.io/badge/Poetry-blueviolet?style=for-the-badge&logo=poetry)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple?style=for-the-badge&logo=bootstrap)

Aplicacao Django para organizar estudos diarios sem virar apenas uma lista de tarefas. O projeto junta cronometro com pausas, diario de aprendizado por sessao, metricas de constancia, planejamento semanal automatico (via OpenRouter com fallback deterministico) e lembretes por e-mail em background.

---

## O que o projeto faz

### Materias e topicos
- Cadastro de materias com cor em hexadecimal e topicos com prioridade (`Alta`, `Media`, `Baixa`).
- Conclusao de materias e topicos com resumo final (`completion_summary`), mantendo o historico de sessoes intacto para consulta na pagina de estudos concluidos.
- Desativacao logica quando o item ja tem sessoes registradas, evitando perda de historico.

### Sessoes de estudo e cronometro
- Timer persistido no banco (`IN_PROGRESS`, `PAUSED`, `COMPLETED`, `ABANDONED`) usando `HTMX` + `Alpine.js`, com suporte a pausas e calculo separado de tempo bruto, pausado e liquido.
- Ao finalizar a sessao, o usuario registra se atingiu o objetivo, o resultado, uma anotacao de aprendizado e o proximo passo.
- A conclusao de uma sessao marca automaticamente o dia estudado (`TaskDay`) para contar no streak.

### Dashboard e acompanhamento
- Streak atual e melhor sequencia de dias estudados.
- Meta semanal de dias e horas, com disponibilidade separada para dias uteis e fins de semana configurada no perfil.
- Grafico de horas liquidas dos ultimos 7 dias, calendario mensal de frequencia e grafico de evolucao por mes/ano.
- Lista de topicos atrasados (sem sessao concluida nos ultimos 7 dias).
- Tema claro e escuro persistido no navegador.

### Weekly Notes e mentoria por IA
- Montagem automatica do cronograma semanal (segunda a domingo) respeitando a carga horaria configurada e priorizando topicos `HIGH` todos os dias.
- Reaproveitamento do plano da semana anterior sem gastar tokens quando a lista de topicos pendentes nao muda.
- Se a API de IA falhar ou der timeout, um gerador deterministico assume automaticamente para o usuario nao ficar sem plano.
- Regeneracao manual sob demanda na dashboard com rate limit de 60s por usuario via Redis.
- Geracao semanal de insights (`StudyInsight`) com resumo, pontos fortes, riscos e proximas acoes.

### Automacao em background (Celery + Redis)
- Lembretes diarios para quem ainda nao estudou no dia, respeitando o fuso horario configurado no perfil do usuario.
- Envio de e-mails transacionais via SMTP do Resend (recuperacao de senha, lembrete diario e aviso do plano semanal) com mascaramento de e-mail nos logs.

| Tarefa Celery Beat | Agendamento | O que faz |
| :--- | :--- | :--- |
| `task.tasks.send_daily_reminders` | Todos os dias as 20:00 | Enfileira lembrete para usuarios ativos sem `TaskDay` registrado no dia |
| `task.tasks.generate_weekly_study_insights` | Segunda-feira as 06:00 | Gera `StudyInsight` da semana anterior para usuarios com sessoes concluidas |
| `task.tasks.generate_weekly_plans` | Segunda-feira as 06:30 | Gera o plano semanal e envia notificacao por e-mail quando um novo plano e criado |

---

## Screenshots

### Autenticacao

#### Cadastro
![Cadastro](screenshots/criar_sua_conta.png)

#### Login
![Login](screenshots/login.png)

#### Redefinicao de senha
![Reset](screenshots/redefinir_senha.png)

### Perfil
![Perfil](screenshots/meu_perfil.png)

### Dashboard
![Dashboard](screenshots/dashboard1.png)

---

## Arquitetura e organizacao

```text
daily_task/
├── app/                   # Settings, URLs, Celery e task generica de e-mail
├── accounts/              # Cadastro, login, reset de senha assincrono e UserProfile
├── task/
│   ├── ai/                # Providers (OpenRouter + registry) e prompts isolados
│   ├── services/          # Analytics, sessoes, catalogo, dashboard, insights e planner
│   ├── views/             # Views separadas por contexto (dashboard, sessoes, catalogo, plano)
│   ├── models.py          # Subject, Topic, StudySession, SessionPause, TaskDay, WeeklyPlan, StudyInsight
│   └── tasks.py           # Tasks Celery com fan-out por usuario
├── utils/                 # Mascaramento de e-mail em logs e helper centralizado de envio
└── docs/plans/            # Planos de evolucao organizados em backlog, in_progress e completed
```

### Stack

- **Backend:** Python 3.11+, Django 5.2, Celery, Redis, Gunicorn, WhiteNoise
- **Frontend:** Django Templates, Bootstrap 5, Alpine.js, HTMX, Chart.js
- **Banco de Dados:** PostgreSQL 15
- **Qualidade e Infra:** Docker, Docker Compose, Poetry, Makefile, Flake8, Black, Isort, Coverage, GitHub Actions

---

## Como rodar

### Com Docker Compose (recomendado)

1. Copie o arquivo de exemplo e preencha as variaveis necessarias:

```bash
cp .env.example .env
```

2. Suba os servicos (`web`, `daily_task_db`, `redis`, `celery` e `celery-beat`):

```bash
docker compose up --build
```

3. Acesse em `http://localhost:8002`.

> Para envio real de e-mails, configure uma API Key valida do Resend em `EMAIL_HOST_PASSWORD` e um remetente verificado em `DEFAULT_FROM_EMAIL`.

### Ambiente local com Poetry

Requer PostgreSQL e Redis disponiveis localmente (ou ajuste `POSTGRES_HOST`, `CELERY_BROKER_URL` e `REDIS_CACHE_URL` no `.env`):

```bash
git clone https://github.com/KaioHerculano/daily_task.git
cd daily_task

cp .env.example .env
poetry install
poetry shell

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Para rodar worker e beat localmente em terminais separados:

```bash
celery -A app worker --loglevel=info
celery -A app beat --loglevel=info
```

---

## Variaveis de ambiente

| Variavel | Obrigatoria | Descricao |
| :--- | :--- | :--- |
| `SECRET_KEY` | Sim | Chave secreta do Django |
| `DEBUG` | Nao | `True` para dev local, `False` em producao (ativa HTTPS/cookies seguros e HSTS) |
| `ALLOWED_HOSTS` | Nao | Lista separada por virgula (padrao `127.0.0.1,localhost`) |
| `CSRF_TRUSTED_ORIGINS` | Nao | Origens confiaveis para CSRF (ex.: `http://localhost:8002`) |
| `ADMIN_URL` | Nao | Prefixo da rota do Django Admin (padrao `admin/`) |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Sim | Conexao com o PostgreSQL (`daily_task_db` no Docker Compose) |
| `REDIS_PASSWORD`, `CELERY_BROKER_URL`, `REDIS_CACHE_URL` | Sim (Docker/Celery) | Conexao autenticada com o Redis para fila Celery e cache de rate limit |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Sim | Configuracao SMTP (padrao `smtp.resend.com`, porta `587`) |
| `BASE_URL` | Nao | URL base usada nos links dos e-mails e `AI_SITE_URL` |
| `AI_PROVIDER`, `AI_MODEL`, `AI_APP_NAME`, `OPENROUTER_API_KEY`, `OPENROUTER_API_URL`, `AI_REQUEST_TIMEOUT` | Nao | Integracao com OpenRouter; se ausentes ou em falha, o planner usa o fallback deterministico |

---

## Comandos uteis (Makefile)

```bash
make run             # Sobe o servidor Django local
make test            # Executa a suite de testes
make test-coverage   # Executa testes com cobertura minima de 80%
make lint            # Verifica flake8, black e isort
make format          # Formata com black/isort e valida com flake8
```

---

## Planos e roadmap

O acompanhamento tecnico das proximas entregas fica em [docs/plans/README.md](docs/plans/README.md):

- Melhorias de padrao open source, CI e cobertura de testes
- Documentacao tecnica completa com MkDocs
- Tela de resumo semanal detalhado e cumulativo com exportacao em PDF via ReportLab

---

## Licenca

Distribuido sob a licenca MIT. Veja [LICENSE](LICENSE).
