from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _safe_text(value: str | None) -> str:
    return escape(str(value or "")).replace("\n", "<br/>")


def _build_pdf_styles() -> dict[str, ParagraphStyle]:
    base_styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "WeeklyReviewTitle",
            parent=base_styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=22,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "WeeklyReviewSubtitle",
            parent=base_styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569"),
            spaceAfter=10,
        ),
        "section": ParagraphStyle(
            "WeeklyReviewSection",
            parent=base_styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1d4ed8"),
            spaceBefore=10,
            spaceAfter=6,
        ),
        "subsection": ParagraphStyle(
            "WeeklyReviewSubsection",
            parent=base_styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#0f172a"),
            spaceBefore=6,
            spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "WeeklyReviewBody",
            parent=base_styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=8,
        ),
        "small": ParagraphStyle(
            "WeeklyReviewSmall",
            parent=base_styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
            spaceAfter=4,
        ),
    }


def _build_metrics_table(review_context: dict, styles: dict[str, ParagraphStyle]) -> Table:
    exec_summary = review_context["executive_summary"]
    plan_summary = review_context["weekly_plan_summary"]
    deliveries = review_context["deliveries"]
    cum_week = review_context["cumulative_until_week"]
    cum_all = review_context["cumulative_all_time"]

    plan_text = (
        f"{plan_summary['completed_items']}/{plan_summary['planned_items']} itens "
        f"({plan_summary['completion_rate']}%)"
        if plan_summary["has_plan"]
        else "Sem plano semanal"
    )

    rows = [
        ["Indicador", "Valor"],
        [
            "Tempo líquido na semana",
            f"{exec_summary['total_duration_label']} "
            f"({exec_summary['study_days']} dia(s), "
            f"{exec_summary['completed_sessions']} sessão(ões))",
        ],
        ["Planejado vs. realizado", plan_text],
        [
            "Entregas da semana",
            f"{deliveries['total_deliveries']} "
            f"({len(deliveries['completed_subjects'])} matéria(s), "
            f"{len(deliveries['completed_topics'])} tópico(s))",
        ],
        [
            "Acumulado até a semana",
            f"{cum_week['total_duration_label']} · "
            f"{cum_week['completed_sessions']} sessão(ões) · "
            f"{cum_week['completed_topics']} tópico(s)",
        ],
        [
            "Histórico geral",
            f"{cum_all['total_duration_label']} · "
            f"{cum_all['study_days']} dia(s) · "
            f"{cum_all['completed_subjects']} matéria(s) / "
            f"{cum_all['completed_topics']} tópico(s)",
        ],
    ]

    formatted_rows = [
        [
            Paragraph(_safe_text(col), styles["small"]) if idx > 0 else col
            for col in row
        ]
        for idx, row in enumerate(rows)
    ]

    table = Table(formatted_rows, colWidths=[5.5 * cm, 11.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _append_narrative_section(
    story: list, review_context: dict, styles: dict[str, ParagraphStyle]
) -> None:
    story.append(Paragraph("Resumo da Semana", styles["section"]))
    narrative = (review_context.get("narrative_summary") or "").strip()
    if not narrative:
        story.append(
            Paragraph(
                _safe_text("Nenhuma atividade registrada neste período."),
                styles["body"],
            )
        )
        return

    paragraphs = [p.strip() for p in narrative.split("\n\n") if p.strip()]
    for paragraph in paragraphs:
        story.append(Paragraph(_safe_text(paragraph), styles["body"]))


def _append_deliveries_section(
    story: list, review_context: dict, styles: dict[str, ParagraphStyle]
) -> None:
    deliveries = review_context["deliveries"]
    story.append(Paragraph("Entregas Concluídas", styles["section"]))
    if deliveries["total_deliveries"] == 0:
        story.append(
            Paragraph(
                _safe_text("Nenhuma matéria ou tópico concluído nesta semana."),
                styles["small"],
            )
        )
        return

    for subject in deliveries["completed_subjects"]:
        summary = subject["completion_summary"] or "Sem resumo registrado."
        story.append(
            Paragraph(
                f"<b>Matéria: {_safe_text(subject['name'])}</b> — "
                f"{_safe_text(summary)}",
                styles["small"],
            )
        )

    for topic in deliveries["completed_topics"]:
        summary = topic["completion_summary"] or "Sem resumo registrado."
        story.append(
            Paragraph(
                f"<b>Tópico: {_safe_text(topic['subject_name'])} / "
                f"{_safe_text(topic['name'])}</b> — {_safe_text(summary)}",
                styles["small"],
            )
        )


def _append_study_diary_section(
    story: list, review_context: dict, styles: dict[str, ParagraphStyle]
) -> None:
    study_diary = review_context["study_diary"]
    story.append(Paragraph("Diário de Estudos e Sessões", styles["section"]))
    if not study_diary:
        story.append(
            Paragraph(
                _safe_text("Nenhuma sessão concluída nesta semana."),
                styles["small"],
            )
        )
        return

    for subject in study_diary:
        story.append(
            Paragraph(
                f"{_safe_text(subject['subject_name'])} "
                f"({_safe_text(subject['total_duration_label'])})",
                styles["subsection"],
            )
        )
        for topic in subject["topics"]:
            story.append(
                Paragraph(
                    f"<b>{_safe_text(topic['topic_name'])}</b> "
                    f"({_safe_text(topic['total_duration_label'])})",
                    styles["small"],
                )
            )
            for session in topic["sessions"]:
                header = (
                    f"[{session['date'].strftime('%d/%m')}] "
                    f"<b>{_safe_text(session['objective_text'])}</b> "
                    f"({_safe_text(session['net_duration_label'])} | "
                    f"{_safe_text(session['objective_achieved_label'])})"
                )
                story.append(Paragraph(header, styles["small"]))
                if session["objective_result"]:
                    story.append(
                        Paragraph(
                            f"Resultado: {_safe_text(session['objective_result'])}",
                            styles["small"],
                        )
                    )
                if session["learning_note"]:
                    story.append(
                        Paragraph(
                            f"Aprendizado: {_safe_text(session['learning_note'])}",
                            styles["small"],
                        )
                    )
                if session["next_step"]:
                    story.append(
                        Paragraph(
                            f"Próximo passo: {_safe_text(session['next_step'])}",
                            styles["small"],
                        )
                    )


def build_weekly_review_pdf(review_context: dict, username: str = "") -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"Resumo Semanal - {review_context['period_label']}",
    )
    styles = _build_pdf_styles()
    subtitle_parts = [f"Período: {review_context['period_label']}"]
    if username:
        subtitle_parts.append(f"Usuário: {username}")

    story = [
        Paragraph("Resumo Semanal de Estudos", styles["title"]),
        Paragraph(_safe_text(" | ".join(subtitle_parts)), styles["subtitle"]),
        HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#cbd5e1")),
        Spacer(1, 10),
    ]

    _append_narrative_section(story, review_context, styles)
    story.append(Paragraph("Métricas e Acumulado", styles["section"]))
    story.append(_build_metrics_table(review_context, styles))
    story.append(Spacer(1, 6))
    _append_deliveries_section(story, review_context, styles)
    _append_study_diary_section(story, review_context, styles)

    doc.build(story)
    return buffer.getvalue()
