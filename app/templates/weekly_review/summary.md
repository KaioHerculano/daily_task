{% autoescape off %}# Resumo Semanal de Estudos ({{ period_label }})

## Resumo Executivo da Semana
- Tempo líquido estudado: {{ executive_summary.total_duration_label }}
- Dias estudados: {{ executive_summary.study_days }}
- Sessões concluídas: {{ executive_summary.completed_sessions }}
- Objetivos: Sim ({{ executive_summary.objective_distribution.YES }}), Parcial ({{ executive_summary.objective_distribution.PARTIAL }}), Não ({{ executive_summary.objective_distribution.NO }}), Pendente ({{ executive_summary.objective_distribution.PENDING }})

## Planejado vs. Realizado (Plano Semanal)
{% if weekly_plan_summary.has_plan %}- Itens concluídos: {{ weekly_plan_summary.completed_items }}/{{ weekly_plan_summary.planned_items }} ({{ weekly_plan_summary.completion_rate }}%)
- Carga horária: {{ weekly_plan_summary.completed_duration_label }} / {{ weekly_plan_summary.planned_duration_label }}
{% else %}- Nenhum plano semanal registrado para este período.
{% endif %}
## Entregas Concluídas
{% if deliveries.total_deliveries == 0 %}- Nenhuma matéria ou tópico concluído nesta semana.
{% else %}{% for subject in deliveries.completed_subjects %}- Matéria concluída: **{{ subject.name }}** — {{ subject.completion_summary|default:"Sem resumo registrado." }}
{% endfor %}{% for topic in deliveries.completed_topics %}- Tópico concluído: **{{ topic.subject_name }} / {{ topic.name }}** — {{ topic.completion_summary|default:"Sem resumo registrado." }}
{% endfor %}{% endif %}
## Diário de Estudos e Aprendizados
{% if not study_diary %}- Nenhuma sessão concluída nesta semana.
{% else %}{% for subject in study_diary %}### {{ subject.subject_name }} ({{ subject.total_duration_label }})
{% for topic in subject.topics %}#### {{ topic.topic_name }} ({{ topic.total_duration_label }})
{% for session in topic.sessions %}- [{{ session.date|date:"d/m" }}] **{{ session.objective_text }}** ({{ session.net_duration_label }} | Objetivo: {{ session.objective_achieved_label }})
{% if session.objective_result %}  - Resultado: {{ session.objective_result }}
{% endif %}{% if session.learning_note %}  - Aprendizado: {{ session.learning_note }}
{% endif %}{% if session.next_step %}  - Próximo passo: {{ session.next_step }}
{% endif %}{% endfor %}{% endfor %}{% endfor %}{% endif %}
## Insights da Semana
{% if not insight %}- Nenhum insight gerado para esta semana.
{% else %}- Resumo: {{ insight.summary }}
{% if insight.strengths %}- Pontos fortes: {{ insight.strengths }}
{% endif %}{% if insight.risks %}- Riscos: {{ insight.risks }}
{% endif %}{% if insight.next_actions %}- Próximas ações: {{ insight.next_actions }}
{% endif %}{% endif %}
## Métricas Cumulativas
- Até esta semana: {{ cumulative_until_week.total_duration_label }}, {{ cumulative_until_week.completed_sessions }} sessões, {{ cumulative_until_week.study_days }} dias estudados, {{ cumulative_until_week.completed_subjects }} matérias e {{ cumulative_until_week.completed_topics }} tópicos concluídos.
- Histórico geral: {{ cumulative_all_time.total_duration_label }}, {{ cumulative_all_time.completed_sessions }} sessões, {{ cumulative_all_time.study_days }} dias estudados, {{ cumulative_all_time.completed_subjects }} matérias e {{ cumulative_all_time.completed_topics }} tópicos concluídos.{% endautoescape %}
