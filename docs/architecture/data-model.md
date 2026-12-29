# Modelo de Dados

O banco de dados utiliza **PostgreSQL 15** com integridade referencial, constraints de unicidade e índices compostos para consultas frequentes no dashboard e no planejador semanal.

## Diagrama Entidade-Relacionamento

```mermaid
erDiagram
    User ||--|| UserProfile : possui
    User ||--o{ Subject : cria
    User ||--o{ StudySession : registra
    User ||--o{ TaskDay : marca
    User ||--o{ DailyReminderLog : recebe
    User ||--o{ StudyInsight : gera
    User ||--o{ WeeklyPlan : possui

    Subject ||--o{ Topic : contem
    Topic ||--o{ StudySession : referencia
    Topic ||--o{ WeeklyPlanItem : compoe
    StudySession ||--o{ SessionPause : registra
    WeeklyPlan ||--o{ WeeklyPlanItem : contem

    UserProfile {
        int id PK
        int user_id FK
        int weekly_goal
        int weekly_goal_hours
        int daily_study_minutes_weekday
        int daily_study_minutes_weekend
        string timezone
        string preferred_study_time
    }

    Subject {
        int id PK
        int user_id FK
        string name
        string color
        boolean is_active
        datetime completed_at
        text completion_summary
    }

    Topic {
        int id PK
        int subject_id FK
        string name
        string priority
        boolean is_active
        datetime completed_at
        text completion_summary
    }

    StudySession {
        int id PK
        int user_id FK
        int topic_id FK
        string objective_text
        string objective_achieved
        text objective_result
        text learning_note
        string next_step
        string mode
        string status
        datetime start_time
        datetime end_time
        int focus_score
    }

    SessionPause {
        int id PK
        int session_id FK
        datetime pause_start
        datetime pause_end
    }

    TaskDay {
        int id PK
        int user_id FK
        date date
    }

    DailyReminderLog {
        int id PK
        int user_id FK
        date date
    }

    StudyInsight {
        int id PK
        int user_id FK
        date week_start
        date week_end
        text summary
        text strengths
        text risks
        text next_actions
        datetime created_at
    }

    WeeklyPlan {
        int id PK
        int user_id FK
        date week_start
        date week_end
        datetime created_at
    }

    WeeklyPlanItem {
        int id PK
        int plan_id FK
        int day_of_week
        int topic_id FK
        int duration_minutes
        boolean is_completed
        datetime completed_at
        int order
    }
```

## Regras e constraints relevantes

- **`StudySession` (`unique_active_study_session_per_user`):** `UniqueConstraint` parcial em `(user)` com `condition=Q(status__in=["IN_PROGRESS", "PAUSED"])`, impedindo no banco mais de uma sessão ativa ou pausada por usuário.
- **`TaskDay` e `DailyReminderLog`:** `unique_together = ("user", "date")`, garantindo idempotência tanto na marcação do dia estudado quanto no envio de lembrete diário.
- **`WeeklyPlan`:** `unique_together = ("user", "week_start")` e índice em `["user", "week_start"]`.
- **`WeeklyPlanItem`:** índices compostos em `["plan", "day_of_week", "order"]` e `["plan", "is_completed"]`.
- **Desativação lógica (`is_active`):** ao excluir `Subject` ou `Topic` que já possui `StudySession` associada, o item é marcado como `is_active = False` para preservar o histórico de tempo líquido e relatórios.
