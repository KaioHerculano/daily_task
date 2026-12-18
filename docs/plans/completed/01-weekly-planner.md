# Planejador Estrategico Semanal de Estudos (Weekly Notes) - Plano de Implementacao

## Diretrizes e Regras do Projeto
- Multiplos Commits por PR: Commits atomicos e focados para cada etapa do PR.
- Zero Comentarios no Codigo: Nao escrever comentarios no codigo. Expressar intencao atraves de codigo limpo, boas praticas, nomenclatura descritiva e tipagem.
- Sem Emojis: Nao utilizar emojis em codigo, templates, logs, documentacao ou mensagens. Usar icones do Bootstrap (ex: bi-*) e badges quando necessario.
- Cobertura Completa de Testes: Toda alteracao de modelo, servico, formulario, view e task deve ter testes automatizados.
- SOLID e Clean Code: Reaproveitar modulos ja existentes (Subject, Topic, ai_providers.py, etc.) evitando duplicacoes desnecessarias.
- Consultas Otimizadas no Banco: Sempre usar indices e select_related/prefetch_related para evitar consultas N+1 e locks no banco de dados.
- Modularidade de Prompts da IA: Manter prompts isolados em modulo proprio com validacao estrita de schema JSON.
- Commits Convencionais: Em ingles, resumidos em uma unica linha (ex: feat(topic): ...).
- Regra de Alinhamento: Em caso de qualquer duvida, nao faca suposicoes: pergunte antes ao usuario.

---

## Roteiro de PRs e Checklist de Execucao

### [x] PR 1: Campo de Prioridade e Gerenciamento de Edicao de Topicos
- [x] Adicionar campo priority no modelo Topic (HIGH, MEDIUM, LOW) com padrao MEDIUM e indice no banco.
- [x] Gerar e aplicar a migration correspondente no banco de dados.
- [x] Atualizar o formulario TopicForm para incluir o campo de prioridade.
- [x] Implementar servico update_topic em task/study_services.py com validacao de posse (usuario so edita os proprios topicos).
- [x] Implementar a view TopicUpdateView em task/views.py e registrar a rota em task/urls.py.
- [x] Atualizar o template com botao de edicao (icone Bootstrap bi-pencil), badges visuais de prioridade e modal/formulario de edicao.
- [x] Adicionar testes unitarios e de integracao:
  - [x] Testes do modelo Topic (padrao, choices de prioridade).
  - [x] Testes de validacao do TopicForm.
  - [x] Testes do servico update_topic (sucesso, tentativa de acesso nao autorizado, dados invalidos).
  - [x] Testes da view TopicUpdateView.
- [x] Commits executados:
  - feat(topic): add priority field to topic model
  - feat(topic): update topic form and service layer
  - feat(topic): add update topic view and route
  - feat(ui): add edit topic button and priority badge in templates
  - test(topic): add unit and integration tests for topic priority and update

---

### [x] PR 2: Configuracao de Disponibilidade de Tempo de Estudo do Usuario
- [x] Adicionar campos de disponibilidade de tempo de estudo (ex: minutos diarios em dias uteis e finais de semana) no perfil do usuario (accounts).
- [x] Atualizar formularios e templates de perfil para edicao dessas preferencias de tempo.
- [x] Adicionar validacoes para evitar intervalos de tempo invalidos.
- [x] Adicionar testes automatizados para as preferencias de estudo no perfil.
- [x] Commits executados:
  - feat(account): add daily study time availability fields to UserProfile model
  - feat(account): update profile form and service layer for study availability
  - feat(ui): render study availability and goal settings in profile template
  - test(account): add unit and integration tests for profile study availability

---

### [x] PR 3: Modelos do Weekly Plan e Camada de Persistencia
- [x] Criar modelo WeeklyPlan (user, week_start, week_end, created_at, restricao unica (user, week_start)).
- [x] Criar modelo WeeklyPlanItem (plan, day_of_week, topic, duration_minutes, is_completed, completed_at, order).
- [x] Adicionar indices compostos no banco de dados para consultas rapidas de itens.
- [x] Gerar e aplicar migration dos novos modelos.
- [x] Implementar funcoes de servico em task/services.py:
  - [x] toggle_plan_item_status(user, item_id)
  - [x] get_current_week_plan(user, reference_date) utilizando select_related('topic__subject').
  - [x] create_weekly_plan(user, week_start, items_data) para persistencia e criacao em lote.
- [x] Registrar WeeklyPlan e WeeklyPlanItem no Django Admin com suporte a inlines e busca.
- [x] Adicionar testes automatizados completos para modelos e servicos criados (93/93 testes passando, 92% de cobertura).
- [x] Commits executados:
  - feat(task): add weekly plan and weekly plan item models
  - feat(task): implement weekly plan persistence and service layer
  - test(task): add unit and integration tests for weekly plan models and services

---

### [x] PR 4: Servico de Planejamento com IA e Modulo Dedicado de Prompt
- [x] Criar modulo isolado de prompts em task/prompts/weekly_planner.py com instrucoes claras e schema JSON estrito.
- [x] Implementar estrategia de otimizacao/reaproveitamento: se topicos ativos, prioridades e disponibilidade de horas nao mudaram desde a semana anterior, replicar a grade semanal anterior sem gastar tokens de IA (salvo force_refresh=True).
- [x] Implementar funcao generate_weekly_plan_with_ai(user, week_start, force_refresh=False) em task/ai_services.py.
- [x] Buscar topicos pendentes ordenados por prioridade, montar payload enxuto e chamar o provider existente (ai_providers.py).
- [x] Implementar parser de resposta, validador de schema e criacao em lote dos itens do plano.
- [x] Implementar gerador deterministico de contingencia (fallback) caso o provedor de IA falhe ou ocorra timeout.
- [x] Adicionar testes automatizados com mocks de respostas de IA (sucesso com JSON valido, JSON invalido, timeout, fallback e reaproveitamento de plano) - 115/115 testes passando, 93% de cobertura.
- [x] Commits executados:
  - feat(ai): create dedicated prompt module for weekly planner
  - feat(ai): implement weekly study plan orchestration service with reuse and fallback
  - test(ai): add unit and integration tests for weekly planner ai and fallback
  - refactor(ai): modularize weekly planner with DTO and daily high priority topics

---

### [x] PR 5: Tarefa Agendada no Celery Beat e Disparo Manual
- [x] Criar task Celery generate_weekly_plans em task/tasks.py processando usuarios ativos em lotes sem locks.
- [x] Configurar agendamento no Celery Beat para todas as segundas-feiras as 06:30 em app/settings.py.
- [x] Criar view protegida com rate-limit WeeklyPlanGenerateView em task/views.py e rota em task/urls.py para permitir regeneracao manual sob demanda.
- [x] Adicionar testes automatizados para a task do Celery e para a view de disparo manual (124/124 testes passando, 93% de cobertura).
- [x] Commits executados:
  - feat(tasks): create weekly plan generation celery task and beat schedule
  - feat(task): add rate-limited manual weekly plan generation view and route
  - test(tasks): add unit and integration tests for weekly plan task and generation view

---

### [x] PR 6: Interface do Weekly Notes no Dashboard e Checklist Interativo
- [x] Criar secao/pagina do Weekly Notes organizada de Segunda a Domingo.
- [x] Exibir badges visuais indicando as prioridades dos topicos com classes Bootstrap (ex: badge bg-danger, bg-warning, bg-secondary).
- [x] Implementar alternancia de conclusao via AJAX/Fetch de forma instantanea sem recarregar a tela.
- [x] Exibir totalizador diario de horas planejadas versus horas concluidas.
- [x] Disponibilizar atalho opcional para iniciar o timer de sessao de estudo com o topico do item pre-selecionado.
- [x] Adicionar testes automatizados para a requisicao AJAX e renderizacao do template.
- [x] Commits executados:
  - feat(task): add weekly plan item toggle view and service context
  - feat(ui): add weekly notes view with interactive task completion
  - test(ui): add unit and integration tests for weekly notes ui and toggle view
