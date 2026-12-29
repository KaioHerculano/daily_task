# Daily Task (Tarefas Diárias)

[![CI Pipeline](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml/badge.svg)](https://github.com/KaioHerculano/daily_task/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)
![Django](https://img.shields.io/badge/Django-5.2-green?style=for-the-badge&logo=django)
![Poetry](https://img.shields.io/badge/Poetry-blueviolet?style=for-the-badge&logo=poetry)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple?style=for-the-badge&logo=bootstrap)

Aplicação Django para organizar e medir estudos diários. Junta cronômetro com pausas, diário de aprendizado por sessão, métricas de constância, planejamento semanal automático e lembretes por e-mail em background.

- **Documentação técnica:** [kaioherculano.github.io/daily_task](https://kaioherculano.github.io/daily_task/) (ou localmente via `make docs-serve`)

---

## Funcionalidades

### Matérias e tópicos
- Cadastro de matérias com cor hexadecimal e tópicos com prioridade (`Alta`, `Média`, `Baixa`).
- Conclusão de matérias e tópicos com resumo final, mantendo o histórico na tela de estudos concluídos.
- Desativação lógica quando já existem sessões registradas, preservando métricas anteriores.

### Sessões de estudo e cronômetro
- Timer persistido no banco (`HTMX` + `Alpine.js`) com pausa, retomada, cancelamento e cálculo de tempo líquido.
- Registro obrigatório ao finalizar a sessão: objetivo atingido, resultado, anotação de aprendizado e próximo passo.
- Marcação automática do dia estudado (`TaskDay`) ao concluir uma sessão.

### Dashboard e métricas
- Streak atual e melhor sequência de dias estudados.
- Meta semanal de dias e horas, com disponibilidade separada para dias úteis e fins de semana no perfil.
- Gráfico de horas líquidas (últimos 7 dias), calendário mensal e tendência anual.
- Lista de tópicos atrasados (sem sessão concluída há mais de 7 dias).
- Tema claro e escuro persistido no navegador.

### Weekly Notes e IA
- Geração do cronograma semanal (segunda a domingo) respeitando a carga horária configurada e priorizando tópicos `Alta`.
- Reaproveitamento automático do plano da semana anterior quando a lista de tópicos pendentes não muda.
- Fallback determinístico caso a API de IA falhe ou dê timeout.
- Regeneração manual na dashboard com rate limit de 60s por usuário via Redis.
- Geração semanal de insights (`StudyInsight`) com resumo, pontos fortes, riscos e próximas ações.

### Lembretes em background
- Lembrete diário por e-mail para quem ainda não estudou no dia, respeitando o fuso horário do perfil.
- Envio assíncrono via Celery + Redis + Resend, com mascaramento de e-mail nos logs.

---

## Como rodar

### Com Docker Compose (recomendado)

1. Crie o `.env` a partir do exemplo e preencha suas credenciais:

```bash
cp .env.example .env
```

2. Suba os containers (`web`, `daily_task_db`, `redis`, `celery` e `celery-beat`):

```bash
docker compose up --build
```

3. Acesse `http://localhost:8002`.

> Para envio real de e-mails, configure uma API Key válida do Resend em `EMAIL_HOST_PASSWORD` e um remetente verificado em `DEFAULT_FROM_EMAIL`.

### Ambiente local com Poetry

Requer PostgreSQL e Redis disponíveis localmente:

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

## Arquitetura e tarefas agendadas

```text
daily_task/
├── app/                   # Settings, URLs, Celery e task genérica de e-mail
├── accounts/              # Cadastro, login, reset de senha assíncrono e UserProfile
├── task/
│   ├── ai/                # Providers (OpenRouter + registry) e prompts isolados
│   ├── services/          # Analytics, sessões, catálogo, dashboard, insights e planner
│   ├── views/             # Views separadas por domínio
│   ├── models.py          # Subject, Topic, StudySession, SessionPause, TaskDay, WeeklyPlan, StudyInsight
│   └── tasks.py           # Tasks Celery com fan-out por usuário
├── utils/                 # Mascaramento de e-mail em logs e helper centralizado de envio
└── docs/plans/            # Planos de evolução (backlog, in_progress e completed)
```

### Stack

- **Backend:** Python 3.11+, Django 5.2, Celery, Redis, Gunicorn, WhiteNoise
- **Frontend:** Django Templates, Bootstrap 5, Alpine.js, HTMX, Chart.js
- **Banco de dados:** PostgreSQL 15
- **Qualidade e infra:** Docker, Docker Compose, Poetry, Makefile, Flake8, Black, Isort, Coverage, GitHub Actions

### Celery Beat

| Tarefa | Agendamento | Função |
| :--- | :--- | :--- |
| `task.tasks.send_daily_reminders` | Diariamente às 20:00 | Enfileira lembrete para usuários ativos sem `TaskDay` no dia |
| `task.tasks.generate_weekly_study_insights` | Segunda-feira às 06:00 | Gera `StudyInsight` da semana anterior por usuário |
| `task.tasks.generate_weekly_plans` | Segunda-feira às 06:30 | Gera plano semanal e notifica por e-mail quando um novo plano é criado |

---

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
| :--- | :--- | :--- |
| `SECRET_KEY` | Sim | Chave secreta do Django |
| `DEBUG` | Não | `True` em dev local; `False` em produção ativa HTTPS, cookies seguros e HSTS |
| `ALLOWED_HOSTS` | Não | Hosts permitidos separados por vírgula (padrão `127.0.0.1,localhost`) |
| `CSRF_TRUSTED_ORIGINS` | Não | Origens confiáveis para CSRF (ex.: `http://localhost:8002`) |
| `ADMIN_URL` | Não | Rota do Django Admin (padrão `admin/`) |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Sim | Credenciais do banco PostgreSQL |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Sim | Host e porta do PostgreSQL (`daily_task_db` e `5432` no Docker) |
| `REDIS_PASSWORD` | Sim | Senha do container Redis |
| `CELERY_BROKER_URL`, `REDIS_CACHE_URL` | Sim | URLs autenticadas do Redis para fila Celery e cache de rate limit |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER` | Sim | Host, porta (`587`) e usuário SMTP (padrão `smtp.resend.com` / `resend`) |
| `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Sim | API Key do Resend e remetente padrão |
| `BASE_URL` | Não | URL base usada nos links dos e-mails |
| `AI_PROVIDER`, `AI_MODEL`, `AI_APP_NAME` | Não | Provedor (`openrouter`), modelo e nome da aplicação |
| `OPENROUTER_API_KEY`, `OPENROUTER_API_URL`, `AI_REQUEST_TIMEOUT` | Não | Credencial, endpoint e timeout da API de IA (sem ela, usa o fallback determinístico) |

---

## Comandos úteis (Makefile)

```bash
make run             # Sobe o servidor Django local
make test            # Executa a suíte de testes
make test-coverage   # Executa testes com cobertura mínima de 80%
make lint            # Verifica flake8, black e isort
make format          # Formata com black/isort e valida com flake8
```

---

## Planos e evolução

O roadmap técnico está organizado em [docs/plans/README.md](docs/plans/README.md):

- Melhorias de padrão open source, CI e cobertura de testes
- Documentação técnica completa com MkDocs
- Tela de resumo semanal detalhado e cumulativo com exportação em PDF via ReportLab

---

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).
