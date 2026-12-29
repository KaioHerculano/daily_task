# Plano 07: Refinamento de Layout do Dashboard (`home.html`)

## Objetivo
Reorganizar a grade principal do dashboard para eliminar o espaco vazio abaixo do grafico `Tendência mensal`, movendo os cards `Tópicos para revisar` e `Calendário` da lateral direita para a coluna esquerda, dispostos lado a lado logo abaixo de `Tendência mensal`, deixando a lateral direita exclusiva para `Meus Estudos`.

## Diretrizes Aplicaveis
- Nao utilizar emojis em templates, codigo ou documentacao.
- Manter compatibilidade total com tema claro e escuro (`--dt-*` CSS variables), responsividade mobile/desktop e todos os modais/scripts Alpine.js e HTMX existentes.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `app/templates/home.html`
- `task/test/test_dashboard_integration.py`

---

## Roteiro de PR e Checklist de Execucao

### PR 1: Reorganizacao da Grade do Dashboard
- [ ] Mover os blocos `Tópicos para revisar` e `Calendário` de `<aside class="tw-space-y-6 xl:tw-col-span-5">` para dentro de `<div class="tw-space-y-6 xl:tw-col-span-7">`, logo abaixo do card `Tendência mensal`.
- [ ] Envolver `Tópicos para revisar` e `Calendário` em um container `tw-grid tw-grid-cols-1 tw-gap-6 lg:tw-grid-cols-2` para ficarem **lado a lado** em telas medias/grandes e empilhados no mobile.
- [ ] Manter `<aside class="tw-space-y-6 xl:tw-col-span-5">` dedicado exclusivamente ao card `Meus Estudos`.
- [ ] Garantir que filtros de mes/ano do `Calendário` e start/end year de `Tendência mensal` continuem preservando os parametros na URL e funcionando normalmente.
- [ ] Validar/atualizar testes em `task/test/test_dashboard_integration.py` confirmando renderizacao dos cards e ausencia de regressao no dashboard.
- Commits sugeridos:
  - `style(ui): move review topics and calendar side by side under monthly trend`
  - `test(ui): verify dashboard layout cards render after grid reorganization`

---

## Criterios de Verificacao
- `make lint` e `poetry run python manage.py test task.test.test_dashboard_integration` passam sem erros.
- Em telas desktop (`xl`), `Tópicos para revisar` e `Calendário` aparecem lado a lado abaixo de `Tendência mensal`, e `Meus Estudos` ocupa a lateral direita sem sobrecarga vertical.
- No mobile (`< lg`), todos os cards empilham em coluna unica sem overflow horizontal.
