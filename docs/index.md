# Daily Task (Tarefas Diárias)

Documentação técnica e de produto do **Daily Task**, aplicação Django para acompanhamento de estudos diários, cronômetro com pausas, diário de aprendizado, planejamento semanal com IA e automações assíncronas com Celery e Redis.

## Visão geral

- **Catálogo de estudos:** matérias com cor personalizada e tópicos com prioridade (`Alta`, `Média`, `Baixa`), conclusão com resumo e preservação de histórico.
- **Sessões e cronômetro:** controle persistido no banco (`IN_PROGRESS`, `PAUSED`, `COMPLETED`, `ABANDONED`) com cálculo de tempo bruto, pausado e líquido.
- **Dashboard e métricas:** streak atual e recorde, meta semanal, horas líquidas dos últimos 7 dias, calendário mensal e tendência anual.
- **Weekly Notes e IA:** geração de cronograma semanal via OpenRouter com reaproveitamento de planos e fallback determinístico, além de insights semanais.
- **Automações:** lembretes diários e notificações assíncronas via Celery, Celery Beat, Redis e Resend.

## Por onde começar

- **Subir com Docker:** [Execução com Docker](getting-started/docker-setup.md)
- **Rodar localmente:** [Instalação Local (Poetry)](getting-started/local-setup.md)
- **Configurar ambiente:** [Variáveis de Ambiente](getting-started/environment-variables.md)
- **Entender a arquitetura:** [Visão Geral da Arquitetura](architecture/overview.md)
- **Guias de engenharia:** [Desenvolvimento](guides/development.md) | [Testes](guides/testing.md) | [Segurança](guides/security.md) | [Contribuição](guides/contributing.md)
- **Acompanhar o roadmap:** [Planos de Implementação](plans/README.md)
