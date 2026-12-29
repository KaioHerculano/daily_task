{% autoescape off %}# Resumo Semanal de Estudos ({{ period_label }})

{% if narrative_summary %}{{ narrative_summary }}{% else %}Nenhuma atividade registrada nesta semana.{% endif %}

## Métricas da Semana e Acumulado
- Semana selecionada: {{ executive_summary.total_duration_label }} líquidos, {{ executive_summary.study_days }} dia(s) estudado(s), {{ executive_summary.completed_sessions }} sessão(ões) concluída(s) e {{ deliveries.total_deliveries }} entrega(s).
- Até esta semana: {{ cumulative_until_week.total_duration_label }} líquidos em {{ cumulative_until_week.completed_sessions }} sessão(ões) ({{ cumulative_until_week.completed_subjects }} matérias e {{ cumulative_until_week.completed_topics }} tópicos concluídos).
- Histórico geral: {{ cumulative_all_time.total_duration_label }} líquidos em {{ cumulative_all_time.completed_sessions }} sessão(ões), {{ cumulative_all_time.study_days }} dia(s) estudado(s), {{ cumulative_all_time.completed_subjects }} matérias e {{ cumulative_all_time.completed_topics }} tópicos concluídos.{% endautoescape %}
