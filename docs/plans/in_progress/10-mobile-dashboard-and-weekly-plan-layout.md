# Plano 10 — Responsividade Mobile do Dashboard e Modularização do Plano Semanal

## Contexto e Causa Raiz

No mobile (`360px` a `430px`), o Dashboard apresentava dois problemas visuais interligados:

1. **Zoom invertido (overflow horizontal)**: `app/templates/home.html` definia apenas 129 classes `.tw-*` inline, mas usava 31 classes `tw-*` não definidas no CSS — entre elas `tw-overflow-x-auto`, `tw-overflow-hidden` e `tw-flex-1`. Sem `tw-overflow-x-auto`, as 7 abas do **Plano Semanal** vazavam horizontalmente para fora do card e do viewport, forçando o navegador mobile a aplicar zoom out na página inteira. Além disso, `.study-dashboard` usava `margin-left/right: calc(50% - 50vw)` sem contenção `overflow-x: clip`, e `html, body` em `app/templates/base.html` não possuíam `overflow-x: clip`.
2. **Card do Plano Semanal quebrado no mobile**: sem `tw-flex-1` e `tw-overflow-hidden`, a barra de progresso do plano semanal colapsava; os chips de dias da semana não rolavam em faixa contida; e o cabeçalho do dia (`Dia da semana (data) Hoje | Meta do dia`) não empilhava em telas estreitas.

## Decisões Arquiteturais

- **Glossário e ADR**: criação de `GLOSSARY.md` na raiz canonizando **Plano Semanal**, **Dia Planejado**, **Item do Plano Semanal** e **Meta Diária**, e registro do `docs/adr/0001-dashboard-css-without-tailwind-build.md`.
- **Extração de CSS e Contrato Automatizado (Seam 1)**: mover o CSS do Dashboard para `task/static/task/css/dashboard.css`, completar todas as 31 classes `tw-*` faltantes e criar o módulo `task/services/css_audit.py` (`find_undefined_utility_classes`) para impedir regressões de classes órfãs.
- **Contenção de Overflow Global (Seam 2)**: aplicar `overflow-x: clip; max-width: 100%;` em `html, body` (`base.html`) preservando `position: sticky` da navbar, e corrigir `.study-dashboard` no mobile.
- **Modularização do Card do Plano Semanal (Seam 2)**: extrair o card para `app/templates/components/_weekly_plan_card.html` com faixa horizontal rolável (`weekly-day-tabs`), `scroll-snap`, auto-scroll para o dia selecionado via Alpine.js e empilhamento limpo do cabeçalho diário no mobile.

## Checklist de Execução

- [x] Atualizar `master` local e criar branch `fix/mobile-dashboard-weekly-plan`.
- [ ] Criar `GLOSSARY.md`, `docs/adr/0001-dashboard-css-without-tailwind-build.md` e registrar o Plano 10 em `mkdocs.yml` e `docs/plans/README.md`.
- [ ] Slice TDD 1: módulo `task/services/css_audit.py` + `task/static/task/css/dashboard.css` com todas as classes `tw-*` definidas e validadas por teste.
- [ ] Slice TDD 2: contenção global de `overflow-x: clip` em `base.html` e ajuste mobile de `.study-dashboard`.
- [ ] Slice TDD 3: extração de `app/templates/components/_weekly_plan_card.html` com faixa horizontal rolável, auto-scroll no dia atual e cabeçalho diário responsivo.
- [ ] Rodar `make lint`, `poetry run python manage.py test` e `make docs-build`, mover plano para `completed/`.
