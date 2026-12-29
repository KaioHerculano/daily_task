# Plano 06: Resumo Semanal Detalhado, Historico Cumulativo e Exportacao em PDF

## Objetivo
Disponibilizar uma tela dedicada de resumo semanal detalhado e cumulativo (`Weekly Review`) consolidando tudo o que foi estudado e entregue na semana anterior (pronta para consulta na segunda-feira) e permitindo navegar por todas as semanas anteriores ja registradas, com geracao assincrona de resumo em texto corrido impessoal em portugues (`WeeklyStudyReview`), copia rapida em Markdown e exportacao em PDF gerada com `WeasyPrint` a partir de template HTML/CSS (`app/templates/weekly_review/report_pdf.html`) focado exclusivamente no cabecalho e no texto corrido.

## Diretrizes Aplicaveis
- Nao utilizar emojis em codigo, logs, templates ou documentacao.
- Nao escrever comentarios no codigo; usar nomenclatura descritiva e tipagem.
- Manter `StudyInsight` do Dashboard separado do resumo semanal detalhado (`WeeklyStudyReview`).
- Usar `select_related`, `prefetch_related`, `TruncWeek` e agregacoes no banco para evitar queries N+1.
- Garantir isolamento estrito por usuario autenticado em todas as consultas e downloads.
- Padronizar datas com `timezone.localdate()` e `timezone.localtime()`.
- Toda alteracao de servico, view, task e gerador de PDF deve ter testes automatizados.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `pyproject.toml`, `poetry.lock`, `Dockerfile` e `.github/workflows/ci.yml`
- `task/models.py`, `task/admin.py` e `task/migrations/0015_weeklystudyreview.py`
- `task/services/weekly_review.py` e `task/services/weekly_review_pdf.py`
- `task/tasks.py` e `app/settings.py` (`CELERY_BEAT_SCHEDULE`)
- `task/views/weekly_review.py` e `task/urls.py`
- `app/templates/weekly_review.html`, `app/templates/weekly_review/summary.md`, `app/templates/weekly_review/narrative_fallback.txt` e `app/templates/weekly_review/report_pdf.html`
- `app/templates/components/_navbar.html`
- `task/test/test_weekly_review.py`

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Camada de Servico de Agregacao Semanal e Historico Cumulativo
- [x] Implementar funcao para listar de forma retroativa todas as semanas com atividade registrada para o usuario (`StudySession`, `TaskDay`, `Topic.completed_at`, `Subject.completed_at`, `WeeklyPlan`, `StudyInsight`, `WeeklyStudyReview`) usando `TruncWeek` e `.distinct()`, retornando `week_start` e `week_end` ordenados da mais recente para a mais antiga.
- [x] Implementar parser seguro para `?week=YYYY-MM-DD`, normalizando sempre para a segunda-feira correspondente e usando a **semana anterior** como padrao quando o parametro estiver ausente ou invalido.
- [x] Implementar servico de consolidacao da semana selecionada contendo resumo executivo, planejado vs. realizado (`WeeklyPlan`), entregas da semana (`completion_summary`) e diario agrupado por materia e topico.
- [x] Implementar calculo de metricas cumulativas (ate a semana selecionada e no historico geral do usuario).
- [x] Implementar gerador de texto estruturado em Markdown via template Django (`app/templates/weekly_review/summary.md`) para copia rapida com um clique.
- [x] Garantir consultas otimizadas com `select_related("topic__subject")`, `prefetch_related("pauses")` e agregacoes SQL.

### PR 2: Tela de Resumo Semanal em Texto Corrido, Geracao IA Dedicada e Navegacao Historica
- [x] Criar model dedicado `WeeklyStudyReview` (`task/models.py` + `0015_weeklystudyreview.py`) separado do `StudyInsight` do Dashboard.
- [x] Criar `WeeklyReviewView` (`LoginRequiredMixin`, `TemplateView`) em `task/views/weekly_review.py` e registrar `/weekly-review/` (`name="weekly_review"`) em `task/urls.py`.
- [x] Implementar geracao dedicada em `task/services/weekly_review.py` (`build_weekly_review_ai_prompt` e `generate_weekly_review_narrative`) exigindo texto corrido em portugues do Brasil (`pt-BR`) e tom impessoal, com fallback automatico em texto corrido (`narrative_fallback.txt`) quando nao houver sintese gerada por IA.
- [x] Offload da geracao para o Celery (`generate_weekly_review_for_user_task` e `generate_weekly_study_reviews` agendada no Beat toda segunda-feira as 06h15) e view `WeeklyReviewGenerateSummaryView` (`/weekly-review/generate-summary/`) com rate limit de 60s.
- [x] Criar template `app/templates/weekly_review.html` com foco na leitura do texto corrido, navegacao historica, botao de copiar texto, temas claro/escuro e detalhamento recolhivel de metricas, entregas e sessoes.
- [x] Adicionar link de navegacao para `weekly_review` em `app/templates/components/_navbar.html` usando icone Bootstrap (`bi-*`).

### PR 3: Exportacao em PDF com WeasyPrint, Refinamento Visual e Testes
- [x] Adicionar `weasyprint` as dependencias principais no `pyproject.toml` e atualizar `poetry.lock`, com dependencias de sistema no `Dockerfile` e `.github/workflows/ci.yml`.
- [x] Criar gerador dedicado `weekly_review_pdf.py` usando `render_to_string` e `weasyprint.HTML(string=html).write_pdf()` com o template `app/templates/weekly_review/report_pdf.html`, consumindo o mesmo dicionario de contexto da tela.
- [x] Estruturar o PDF em A4 (`@page { size: A4; margin: 2cm; }`) com suporte a acentuacao UTF-8 contendo exclusivamente o cabecalho (titulo, periodo e usuario) e o **Resumo da Semana** em texto corrido.
- [x] Garantir autoescape automatico do template HTML do Django para caracteres como `<`, `>` e `&` em notas do usuario.
- [x] Criar `WeeklyReviewPDFView` (`LoginRequiredMixin`, `View`) em `/weekly-review/export/pdf/?week=YYYY-MM-DD` (`name="weekly_review_pdf"`) retornando `HttpResponse` com `content_type="application/pdf"` e `Content-Disposition: attachment; filename="resumo-semanal-YYYY-MM-DD.pdf"`.
- [x] Reorganizar `app/templates/weekly_review.html` em layout de 2 colunas com resumo recolhivel ("Ler resumo completo") e barra superior limpa.

### PR 4: Testes Automatizados e Verificacao (integrado aos PRs 1-3)
- [x] Criar `task/test/test_weekly_review.py` cobrindo:
  - Listagem retroativa de semanas disponiveis (ignora dados de outros usuarios).
  - Padrao abrindo na semana anterior e fallback seguro para `?week=invalido`.
  - Calculo exato de horas liquidas (descontando pausas), entregas concluidas na semana, `WeeklyPlan` planejado vs. realizado e metricas cumulativas ate a semana selecionada e no historico geral.
  - Separacao estrita entre `WeeklyStudyReview` e `StudyInsight`, enfileiramento assincrono com rate limit e estado vazio.
  - Estabilidade do numero de queries com `CaptureQueriesContext`.
  - Renderizacao da `WeeklyReviewView`, exigencia de login e isolamento por usuario.
  - Geracao do PDF em `weekly_review_pdf.py` (incluindo caracteres especiais `<`, `>`, `&` e acentos) e resposta HTTP da `WeeklyReviewPDFView` verificando `status_code == 200`, `Content-Type == application/pdf`, `Content-Disposition` e assinatura binaria `%PDF-`.

---

## Criterios de Verificacao
- `make lint` e `make docs-build` passam sem warnings ou erros.
- `poetry run python manage.py test task.test.test_weekly_review` e toda a suite passam no CI sem regressoes.
- Acessar `/weekly-review/` exibe o resumo da semana anterior em texto corrido impessoal com navegacao historica e detalhamento recolhivel.
- Baixar `/weekly-review/export/pdf/?week=YYYY-MM-DD` gera um PDF valido contendo exclusivamente cabecalho e texto corrido do usuario autenticado.
- Nenhuma nota ou entrega de outro usuario e exposta na pagina ou no PDF exportado.
