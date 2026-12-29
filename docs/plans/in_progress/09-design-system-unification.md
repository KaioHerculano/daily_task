# Plano 09: Unificação Visual e Design System

## Objetivo
Aplicar a identidade visual da landing page (`matte dark navy` com destaque em azul `#3b82f6`, bordas finas de `1px` e tipografia `Space Grotesk` + `Inter` + `JetBrains Mono`) em toda a aplicação (`base.html`, navbar, cronômetro, autenticação, perfil e telas internas), mantendo o alternador de tema **Claro / Escuro / Automático** totalmente funcional (com o modo escuro como padrão para novos visitantes).

## Diretrizes Aplicáveis
- Não utilizar emojis em templates, código ou documentação.
- Manter compatibilidade com `[data-bs-theme="light"]` e `[data-bs-theme="dark"]` e com os scripts Alpine.js e HTMX existentes.
- Preservar todos os seletores/IDs e textos validados pelos testes automatizados.
- Commits convencionais em inglês em uma única linha.

## Escopo e Arquivos Afetados
- `app/templates/base.html`
- `app/templates/components/_navbar.html`
- `app/templates/components/_timer_widget.html`
- `accounts/templates/registration/login.html`, `register.html`, `password_reset_*.html` e `accounts/templates/profile.html`
- `app/templates/home.html`, `app/templates/weekly_review.html` e `app/templates/completed_studies.html`

---

## Roteiro de PRs e Checklist de Execução

### PR 1: Base, Tokens Globais, Tipografia, Navbar e Cronômetro
- [ ] Atualizar `app/templates/base.html` substituindo `Poppins` por `Space Grotesk`, `Inter` e `JetBrains Mono`, definindo `'dark'` como padrão quando não houver preferência salva no `localStorage` e declarando os tokens `--dt-*` para os modos claro e escuro.
- [ ] Estilizar globalmente `.card`, `.modal-content`, `.form-control`, `.form-select`, `.dropdown-menu`, `.btn-primary`, `.study-navbar` e `.study-footer` com os tokens `--dt-*`.
- [ ] Refinar `app/templates/components/_navbar.html` com `.dt-brand-icon`, `Space Grotesk`, proteção `{% if user.is_authenticated %}` e menu mobile colapsável para usuários autenticados.
- [ ] Refinar `app/templates/components/_timer_widget.html` aplicando `dt-mono` no contador e bordas/superfícies consistentes com `--dt-*`.
- Commits sugeridos:
  - `docs(plans): add plan 09 for design system unification`
  - `style(ui): unify base design tokens, typography, responsive navbar, and timer widget`

### PR 2: Telas de Autenticação e Perfil
- [ ] Redesenhar `accounts/templates/registration/login.html` e `register.html` no padrão matte navy (`--dt-surface`, borda `1px`, inputs com foco `#3b82f6`, títulos `Space Grotesk`).
- [ ] Redesenhar `password_reset_form.html`, `password_reset_done.html`, `password_reset_confirm.html` e `password_reset_complete.html`.
- [ ] Alinhar `accounts/templates/profile.html` aos tokens `--dt-*` e à tipografia unificada.

### PR 3: Telas Internas (Dashboard, Resumo Semanal e Concluídos)
- [ ] Alinhar `app/templates/home.html`, `app/templates/weekly_review.html` e `app/templates/completed_studies.html` aos tokens `--dt-*` e aplicar `dt-mono` nos KPIs, horas e contadores.
- [ ] Validar `make lint`, `make docs-build` e suíte completa de testes, movendo o Plano 09 para `docs/plans/completed/`.

---

## Critérios de Verificação
- Alternar entre `Claro`, `Escuro` e `Automático` funciona em todas as páginas internas sem perda de contraste.
- `make lint`, `make docs-build` e todos os testes passam sem regressões.
