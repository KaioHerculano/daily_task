# Plano 08: Landing Page de Portfólio na Rota `/`

## Objetivo
Disponibilizar uma landing page moderna e interativa na rota `/` (`LandingView`) para visitantes não autenticados, apresentando o valor completo do `daily_task` para portfólio (sem vendas fictícias), com componentes reais recriados em HTML + Alpine.js e redirecionamento automático para `/dashboard/` quando o usuário já estiver autenticado.

## Decisões Visuais e Técnicas
- **Identidade visual:** tema matte dark navy (`#0b1120`, `#111827`, `#0f172a`), bordas finas (`#1e293b` / `#334155`), destaque único em azul `#3b82f6` e zero degradês chamativos.
- **Tipografia personalizada:** `Space Grotesk` (títulos), `Inter` (corpo) e `JetBrains Mono` (horas, streaks e métricas).
- **Componentes recriados em HTML:** preview interativo do Hero (KPIs dinâmicos + gráfico semanal + abas `Seg`/`Ter`/`Qua` com checkboxes), Bento Grid de recursos (`Cronograma Estratégico`, `Calendário de Constância` 7 colunas, `Resumo Semanal com IA e PDF` expansível, `Tópicos para Revisar & Tendência`), fluxo em 3 passos e rodapé técnico Open Source.
- **Roteamento:** `/` exibe a landing para visitantes deslogados e redireciona autenticados para `/dashboard/` (`name="dashboard"`, `LOGIN_REDIRECT_URL = "dashboard"`).

## Referência Visual

![Preview de referência](../../assets/landing-page-preview.jpg)

---

## Checklist de Execução
- [x] Criar `LandingView` em `task/views/landing.py`, exportar em `task/views/__init__.py`, registrar `/` (`name="landing"`) e `/dashboard/` (`name="dashboard"`) em `task/urls.py` e atualizar `LOGIN_REDIRECT_URL = "dashboard"` em `app/settings.py`.
- [x] Criar template interativo `app/templates/landing.html` com fontes personalizadas, paleta matte dark navy e componentes HTML recriados com Alpine.js.
- [x] Adicionar testes em `task/test/test_landing.py` cobrindo visitante anônimo em `/`, redirect autenticado em `/` e proteção/renderização de `/dashboard/`.
- [x] Anexar imagem de referência em `docs/assets/landing-page-preview.jpg` e documentar o Plano 08 em `docs/plans/completed/08-portfolio-landing-page.md`.

## Critérios de Verificação
- `make format && make lint && make docs-build` passam sem erros.
- `poetry run python manage.py test task.test.test_landing` e toda a suíte passam no CI sem regressões.
