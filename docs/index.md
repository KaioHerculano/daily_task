# Daily Task (Tarefas Diárias)

Documentação técnica e de produto do **Daily Task**, aplicação Django para acompanhamento de estudos diários, cronômetro com pausas, diário de aprendizado, planejamento semanal com IA e automações assíncronas com Celery e Redis.

## Visão geral

- **Catálogo de estudos:** matérias com cor personalizada e tópicos com prioridade (`Alta`, `Média`, `Baixa`), conclusão com resumo e preservação de histórico.
- **Sessões e cronômetro:** controle persistido no banco (`IN_PROGRESS`, `PAUSED`, `COMPLETED`, `ABANDONED`) com cálculo de tempo bruto, pausado e líquido.
- **Dashboard e métricas:** streak atual e recorde, meta semanal, horas líquidas dos últimos 7 dias, calendário mensal e tendência anual.
- **Weekly Notes e IA:** geração de cronograma semanal via OpenRouter com reaproveitamento de planos e fallback determinístico, além de insights semanais.
- **Automações:** lembretes diários e notificações assíncronas via Celery, Celery Beat, Redis e Resend.

## Navegação rápida

- Consulte o ciclo de planos e o roadmap em [Planos de Implementação](plans/README.md).
- Os guias de instalação, arquitetura e engenharia serão adicionados na próxima etapa deste plano.
