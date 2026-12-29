# Plano 06: Resumo Semanal Detalhado, Historico Cumulativo e Exportacao em PDF

## Objetivo
Disponibilizar uma tela dedicada de resumo semanal detalhado e cumulativo (`Weekly Review`) consolidando tudo o que foi estudado e entregue na semana anterior (pronta para consulta na segunda-feira) e permitindo navegar por todas as semanas anteriores ja registradas, com copia rapida em texto/Markdown e exportacao em PDF gerada programaticamente em Python com `ReportLab` (sem templates HTML manuais).

## Diretrizes Aplicaveis
- Nao utilizar emojis em codigo, logs, templates ou documentacao.
- Nao escrever comentarios no codigo; usar nomenclatura descritiva e tipagem.
- Aproveitar os modelos ja existentes (`StudySession`, `SessionPause`, `TaskDay`, `Subject`, `Topic`, `WeeklyPlan`, `WeeklyPlanItem`, `StudyInsight`) sem criar migrations desnecessarias.
- Usar `select_related`, `prefetch_related` e agregacoes no banco para evitar queries N+1.
- Garantir isolamento estrito por usuario autenticado em todas as consultas e downloads.
- Padronizar datas com `timezone.localdate()` e `timezone.localtime()`.
- Toda alteracao de servico, view e gerador de PDF deve ter testes automatizados.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `pyproject.toml` e `poetry.lock`
- `task/services/weekly_review.py` (ou `task/services.py`, caso executado antes do Plano 03)
- `task/services/weekly_review_pdf.py` (ou modulo dedicado em `task/`)
- `task/views.py` (ou `task/views/weekly_review.py`, caso executado apos o Plano 03)
- `task/urls.py`
- `app/templates/weekly_review.html`
- `app/templates/components/_navbar.html`
- `task/test/test_weekly_review.py`

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Camada de Servico de Agregacao Semanal e Historico Cumulativo
- [x] Implementar funcao para listar de forma retroativa todas as semanas com atividade registrada para o usuario (`StudySession`, `TaskDay`, `Topic.completed_at`, `Subject.completed_at`, `WeeklyPlan`, `StudyInsight`), retornando `week_start` (segunda-feira) e `week_end` (domingo) ordenados da mais recente para a mais antiga.
- [x] Implementar parser seguro para `?week=YYYY-MM-DD`, normalizando sempre para a segunda-feira correspondente e usando a **semana anterior** (`timezone.localdate() - timedelta(days=timezone.localdate().weekday() + 7)`) como padrao quando o parametro estiver ausente ou invalido.
- [x] Implementar servico de consolidacao da semana selecionada contendo:
  - Resumo executivo semanal: total de horas liquidas (`net_time`), dias estudados (`TaskDay`), sessoes concluidas e distribuicao de `objective_achieved` (`YES`, `PARTIAL`, `NO`, `PENDING`).
  - Planejado vs. realizado: minutos e itens planejados versus concluidos no `WeeklyPlan` da semana selecionada.
  - Entregas da semana: `Subject` e `Topic` com `completed_at` dentro da semana, incluindo `completion_summary`.
  - Diario de estudos consolidado agrupado por materia e topico: `objective_text`, `objective_result`, `learning_note`, `next_step` e duracao liquida.
  - Bloco de `StudyInsight` da semana (`summary`, `strengths`, `risks`, `next_actions`), quando ja gerado pelo Celery Beat na segunda-feira as 06h.
- [x] Implementar calculo de metricas cumulativas (ate a semana selecionada e no historico geral do usuario):
  - Total acumulado de horas liquidas.
  - Total acumulado de sessoes concluidas e dias estudados.
  - Total acumulado de materias e topicos finalizados.
- [x] Implementar gerador de texto estruturado em Markdown limpo a partir do mesmo dicionario de contexto para copia rapida com um clique.
- [x] Garantir consultas otimizadas com `select_related("topic__subject")` e `prefetch_related("pauses")`.
- Commits sugeridos:
  - `feat(weekly-review): add cumulative weekly aggregation and history service`
  - `feat(weekly-review): add plain markdown summary builder for quick copy`

### PR 2: Tela de Resumo Semanal Cumulativo, Sintese IA em Portugues e Navegacao Historica
- [x] Criar `WeeklyReviewView` (`LoginRequiredMixin`, `TemplateView`) em `task/views/weekly_review.py` e registrar a rota `/weekly-review/` (`name="weekly_review"`) em `task/urls.py`.
- [x] Enriquecer `task/services/insights.py` com entregas concluidas (`completion_summary`) e resumo do plano semanal no payload, exigindo resposta obrigatoriamente em portugues do Brasil (`pt-BR`).
- [x] Criar `WeeklyReviewGenerateInsightView` (`/weekly-review/generate-insight/`) com rate limit de 60s via cache para gerar ou atualizar a sintese com IA sob demanda sem vazar erros internos.
- [x] Criar template `app/templates/weekly_review.html` seguindo o layout Bootstrap e tema claro/escuro ja existentes no projeto:
  - Cabecalho com periodo da semana selecionada (`DD/MM/YYYY - DD/MM/YYYY`), botoes de semana anterior/proxima, seletor de historico de semanas e botao de copiar resumo (clipboard). (Botao de exportar PDF entra no PR 3.)
  - Cards de metricas da semana selecionada e cards de metricas cumulativas.
  - Secao de sintese com IA (`StudyInsight`) com botao sob demanda.
  - Secao de entregas concluidas (`Subject` e `Topic` com `completion_summary`).
  - Secao de aprendizados e sessoes agrupadas por materia e topico (`objective_result`, `learning_note`, `next_step`).
  - Estado vazio amigavel quando nao houver registros.
- [x] Adicionar link de navegacao para `weekly_review` em `app/templates/components/_navbar.html` usando icone Bootstrap (`bi-*`).
- Commits sugeridos:
  - `feat(weekly-review): enrich weekly insight prompt in pt-BR with deliveries and plan summary`
  - `feat(weekly-review): add WeeklyReviewView, insight trigger view, and routes`
  - `feat(ui): add cumulative weekly review page and navbar link`

### PR 3: Exportacao em PDF com ReportLab (Python Puro)
- [ ] Adicionar `reportlab` as dependencias principais no `pyproject.toml` e atualizar `poetry.lock` (sem dependencias pesadas de sistema operacional no container Docker).
- [ ] Criar gerador dedicado `weekly_review_pdf.py` usando `ReportLab Platypus` (`SimpleDocTemplate`, `Paragraph`, `Table`, `TableStyle`, `Spacer`, `getSampleStyleSheet`) e `io.BytesIO`, consumindo o mesmo dicionario de contexto da tela (sem duplicar regras de negocio e sem template HTML manual).
- [ ] Estruturar o PDF de forma limpa e legivel em A4 com suporte correto a acentuacao UTF-8:
  - Titulo, nome do usuario e periodo da semana.
  - Tabela resumo da semana e metricas cumulativas.
  - Planejado vs. realizado do `WeeklyPlan`.
  - Entregas concluidas (`completion_summary`).
  - Consolidado de sessoes e aprendizados por materia/topico.
  - Sintese do `StudyInsight` (quando disponivel).
- [ ] Tratar escapes de marcacao XML/HTML antes de passar textos do usuario para `Paragraph` (`xml.sax.saxutils.escape`), evitando falhas de renderizacao quando notas contiverem caracteres como `<`, `>` ou `&`.
- [ ] Criar `WeeklyReviewPDFView` (`LoginRequiredMixin`, `View`) em `/weekly-review/export/pdf/?week=YYYY-MM-DD` (`name="weekly_review_pdf"`) retornando `HttpResponse` com `content_type="application/pdf"` e `Content-Disposition: attachment; filename="resumo-semanal-YYYY-MM-DD.pdf"`.
- Commits sugeridos:
  - `chore(deps): add reportlab dependency for programmatic PDF export`
  - `feat(weekly-review): implement ReportLab Platypus PDF generator`
  - `feat(weekly-review): add WeeklyReviewPDFView and export route`

### PR 4: Testes Automatizados e Verificacao
- [ ] Criar `task/test/test_weekly_review.py` cobrindo:
  - Listagem retroativa de semanas disponiveis (ignora dados de outros usuarios).
  - Padrao abrindo na semana anterior e fallback seguro para `?week=invalido`.
  - Calculo exato de horas liquidas (descontando pausas), entregas concluidas na semana, `WeeklyPlan` planejado vs. realizado e metricas cumulativas ate a semana selecionada e no historico geral.
  - Integracao com `StudyInsight` da semana e estado vazio quando nao houver insight ou sessoes.
  - Estabilidade do numero de queries com `CaptureQueriesContext`.
  - Renderizacao da `WeeklyReviewView`, exigencia de login e isolamento por usuario.
  - Geracao do PDF em `weekly_review_pdf.py` (incluindo notas com caracteres especiais `<`, `>`, `&` e acentos) e resposta HTTP da `WeeklyReviewPDFView` verificando `status_code == 200`, `Content-Type == application/pdf`, `Content-Disposition` e assinatura binaria `%PDF-`.
- Commits sugeridos:
  - `test(weekly-review): add unit and integration tests for review page and PDF export`

---

## Criterios de Verificacao
- `poetry run python manage.py test task.test.test_weekly_review` e toda a suite passam sem regressoes.
- `poetry run python manage.py makemigrations --check --dry-run` confirma zero migrations pendentes.
- Acessar `/weekly-review/` na segunda-feira exibe os dados consolidados da semana anterior e permite navegar entre todas as semanas passadas.
- Baixar `/weekly-review/export/pdf/?week=YYYY-MM-DD` gera um arquivo PDF valido e legivel contendo os dados semanais e cumulativos do usuario autenticado.
- Nenhuma nota ou entrega de outro usuario e exposta na pagina ou no PDF exportado.
