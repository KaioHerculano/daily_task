# Visão Geral da Arquitetura

O **Daily Task** segue uma arquitetura modular em Django com separação clara entre camada HTTP (`views` / `forms`), regras de negócio (`services`), integrações externas (`ai`) e persistência (`models`).

## Estrutura de pacotes

```text
daily_task/
├── app/
│   ├── settings.py        # Configurações Django, Celery, Cache Redis e Segurança
│   ├── urls.py            # Roteamento raiz (inclui ADMIN_URL configurável)
│   ├── celery.py          # Instância Celery e autodiscovery de tasks
│   └── tasks.py           # Task genérica assíncrona send_email_task
├── accounts/
│   ├── models.py          # UserProfile e validador de timezone IANA
│   ├── forms.py           # Registro, perfil e AsyncPasswordResetForm
│   ├── services.py        # update_user_profile com whitelist de campos
│   ├── signals.py         # Criação automática de UserProfile via post_save
│   └── views.py           # RegisterView e ProfileView
├── task/
│   ├── ai/
│   │   ├── providers.py   # Protocol AIProvider, PROVIDER_REGISTRY e OpenRouterProvider
│   │   └── prompts/       # Prompts isolados e validação por DTO
│   ├── services/
│   │   ├── analytics.py   # Streak, metas, tempo líquido, calendário e tendência
│   │   ├── catalog.py     # CRUD e conclusão de Subject e Topic
│   │   ├── dashboard.py   # Agregação de contexto para dashboard e estudos concluídos
│   │   ├── formatting.py  # Formatação de horas e minutos
│   │   ├── insights.py    # Geração e validação de StudyInsight
│   │   ├── sessions.py    # Máquina de estados de StudySession com locks atômicos
│   │   ├── validators.py  # Helper require_non_empty
│   │   ├── weekly_plan.py # Consulta e toggle de itens do WeeklyPlan
│   │   └── weekly_planner.py # Orquestração IA + reaproveitamento + fallback determinístico
│   ├── views/
│   │   ├── catalog.py     # Criação, edição, conclusão e exclusão de matérias/tópicos
│   │   ├── dashboard.py   # DashboardView e CompletedStudiesView
│   │   ├── sessions.py    # Endpoints JSON do cronômetro e TimerWidgetView (HTMX)
│   │   └── weekly_plan.py # WeeklyPlanGenerateView e WeeklyPlanItemToggleView
│   ├── models.py          # Entidades de domínio de estudo e planejamento
│   ├── tasks.py           # Tasks periódicas e fan-out por usuário
│   └── exceptions.py      # Exceções de domínio (TimerPersistenceError e subclasses)
└── utils/
    ├── email.py           # Helper centralizado send_email_message
    └── security.py        # Mascaramento de PII (mask_email) para logs
```

## Fluxo de camadas

```mermaid
flowchart LR
    Request["HTTP Request / Template"] --> Views["Views (task/views, accounts/views)"]
    Views --> Forms["Forms / Validação"]
    Views --> Services["Services (task/services, accounts/services)"]
    Services --> Models["Models (Django ORM + PostgreSQL)"]
    Services --> AI["AI Providers (task/ai)"]
    Views --> Celery["Celery Tasks (Redis Broker)"]
    Celery --> Services
    Celery --> Email["utils/email.py (Resend SMTP)"]
```

## Decisões arquiteturais principais

- **Desacoplamento HTTP na camada de serviços:** funções de analytics (`get_calendar_data`, `get_monthly_chart_data`) recebem parâmetros tipados (`month`, `year`, `start_year`, `end_year`) extraídos pela `DashboardView`, sem depender de `HttpRequest`.
- **Modularização interna sem quebra de schema:** toda a evolução de `task/` foi feita mantendo `task/models.py` intacto, preservando o histórico de migrations.
- **Envio de e-mail centralizado:** `utils/email.py` concentra `EmailMultiAlternatives`, configuração padrão de remetente e logging mascarado com `mask_email`.
