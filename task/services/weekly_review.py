from datetime import date, datetime, time, timedelta

from django.utils import timezone

from task.models import StudyInsight, StudySession, Subject, TaskDay, Topic, WeeklyPlan
from task.services.formatting import format_duration_minutes

OBJECTIVE_ACHIEVED_LABELS = {
    StudySession.ObjectiveAchieved.YES: "Sim",
    StudySession.ObjectiveAchieved.PARTIAL: "Parcial",
    StudySession.ObjectiveAchieved.NO: "Não",
    StudySession.ObjectiveAchieved.PENDING: "Pendente",
}


def normalize_week_start(target_date: date) -> date:
    return target_date - timedelta(days=target_date.weekday())


def get_default_review_week_start(reference_date: date | None = None) -> date:
    today = reference_date or timezone.localdate()
    return today - timedelta(days=today.weekday() + 7)


def parse_review_week_param(
    week_param: str | None, reference_date: date | None = None
) -> date:
    if not week_param:
        return get_default_review_week_start(reference_date)
    try:
        parsed_date = date.fromisoformat(week_param.strip())
    except (ValueError, AttributeError):
        return get_default_review_week_start(reference_date)
    return normalize_week_start(parsed_date)


def _week_datetime_bounds(week_start: date) -> tuple[datetime, datetime]:
    current_tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(week_start, time.min), current_tz)
    end_dt = start_dt + timedelta(days=7)
    return start_dt, end_dt


def _format_period_label(week_start: date, week_end: date) -> str:
    return f"{week_start.strftime('%d/%m/%Y')} - {week_end.strftime('%d/%m/%Y')}"


def _session_net_minutes(session: StudySession) -> int:
    net_seconds = max(0, int(session.net_time.total_seconds()))
    return round(net_seconds / 60)


def _session_reference_dt(session: StudySession) -> datetime:
    return session.end_time or session.start_time


def _collect_user_completed_sessions(user) -> list[StudySession]:
    return list(
        StudySession.objects.filter(
            user=user,
            status=StudySession.Status.COMPLETED,
        )
        .select_related("topic__subject")
        .prefetch_related("pauses")
        .order_by("start_time", "id")
    )


def get_available_review_weeks(user, reference_date: date | None = None) -> list[dict]:
    week_starts: set[date] = set()

    session_dates = StudySession.objects.filter(
        user=user,
        status=StudySession.Status.COMPLETED,
    ).values_list("end_time", "start_time")
    for end_time, start_time in session_dates:
        ref_dt = end_time or start_time
        if ref_dt:
            week_starts.add(normalize_week_start(timezone.localtime(ref_dt).date()))

    for day_date in TaskDay.objects.filter(user=user).values_list("date", flat=True):
        week_starts.add(normalize_week_start(day_date))

    for completed_at in Topic.objects.filter(
        subject__user=user, completed_at__isnull=False
    ).values_list("completed_at", flat=True):
        week_starts.add(normalize_week_start(timezone.localtime(completed_at).date()))

    for completed_at in Subject.objects.filter(
        user=user, completed_at__isnull=False
    ).values_list("completed_at", flat=True):
        week_starts.add(normalize_week_start(timezone.localtime(completed_at).date()))

    for plan_week in WeeklyPlan.objects.filter(user=user).values_list(
        "week_start", flat=True
    ):
        week_starts.add(normalize_week_start(plan_week))

    for insight_week in StudyInsight.objects.filter(user=user).values_list(
        "week_start", flat=True
    ):
        week_starts.add(normalize_week_start(insight_week))

    sorted_weeks = sorted(week_starts, reverse=True)
    return [
        {
            "week_start": ws,
            "week_end": ws + timedelta(days=6),
            "iso_week_start": ws.isoformat(),
            "label": _format_period_label(ws, ws + timedelta(days=6)),
        }
        for ws in sorted_weeks
    ]


def _build_executive_summary(
    week_sessions: list[StudySession], study_days_count: int
) -> dict:
    total_net_minutes = sum(_session_net_minutes(s) for s in week_sessions)
    distribution = {
        StudySession.ObjectiveAchieved.YES: 0,
        StudySession.ObjectiveAchieved.PARTIAL: 0,
        StudySession.ObjectiveAchieved.NO: 0,
        StudySession.ObjectiveAchieved.PENDING: 0,
    }
    for session in week_sessions:
        if session.objective_achieved in distribution:
            distribution[session.objective_achieved] += 1

    return {
        "total_net_minutes": total_net_minutes,
        "total_net_hours": round(total_net_minutes / 60, 2),
        "total_duration_label": format_duration_minutes(total_net_minutes),
        "study_days": study_days_count,
        "completed_sessions": len(week_sessions),
        "objective_distribution": distribution,
    }


def _build_weekly_plan_summary(user, week_start: date) -> dict:
    plan = (
        WeeklyPlan.objects.filter(user=user, week_start=week_start)
        .prefetch_related("items")
        .first()
    )
    if not plan:
        return {
            "has_plan": False,
            "planned_items": 0,
            "completed_items": 0,
            "planned_minutes": 0,
            "completed_minutes": 0,
            "planned_duration_label": format_duration_minutes(0),
            "completed_duration_label": format_duration_minutes(0),
            "completion_rate": 0,
        }

    items = list(plan.items.all())
    planned_items = len(items)
    completed_items = sum(1 for item in items if item.is_completed)
    planned_minutes = sum(item.duration_minutes for item in items)
    completed_minutes = sum(
        item.duration_minutes for item in items if item.is_completed
    )
    completion_rate = (
        round((completed_items / planned_items) * 100) if planned_items else 0
    )

    return {
        "has_plan": True,
        "planned_items": planned_items,
        "completed_items": completed_items,
        "planned_minutes": planned_minutes,
        "completed_minutes": completed_minutes,
        "planned_duration_label": format_duration_minutes(planned_minutes),
        "completed_duration_label": format_duration_minutes(completed_minutes),
        "completion_rate": completion_rate,
    }


def _build_deliveries(user, start_dt: datetime, end_dt: datetime) -> dict:
    completed_subjects = [
        {
            "id": subject.id,
            "name": subject.name,
            "color": subject.color,
            "completed_at": timezone.localtime(subject.completed_at),
            "completion_summary": subject.completion_summary,
        }
        for subject in Subject.objects.filter(
            user=user,
            completed_at__gte=start_dt,
            completed_at__lt=end_dt,
        ).order_by("completed_at", "id")
    ]

    completed_topics = [
        {
            "id": topic.id,
            "name": topic.name,
            "subject_name": topic.subject.name,
            "subject_color": topic.subject.color,
            "completed_at": timezone.localtime(topic.completed_at),
            "completion_summary": topic.completion_summary,
        }
        for topic in Topic.objects.filter(
            subject__user=user,
            completed_at__gte=start_dt,
            completed_at__lt=end_dt,
        )
        .select_related("subject")
        .order_by("completed_at", "id")
    ]

    return {
        "completed_subjects": completed_subjects,
        "completed_topics": completed_topics,
        "total_deliveries": len(completed_subjects) + len(completed_topics),
    }


def _build_study_diary(week_sessions: list[StudySession]) -> list[dict]:
    subjects_map: dict[int, dict] = {}
    topics_map: dict[tuple[int, int], dict] = {}

    for session in week_sessions:
        topic = session.topic
        subject = topic.subject

        if subject.id not in subjects_map:
            subjects_map[subject.id] = {
                "subject_id": subject.id,
                "subject_name": subject.name,
                "subject_color": subject.color,
                "total_net_minutes": 0,
                "total_duration_label": format_duration_minutes(0),
                "topics": [],
            }

        topic_key = (subject.id, topic.id)
        if topic_key not in topics_map:
            topic_entry = {
                "topic_id": topic.id,
                "topic_name": topic.name,
                "total_net_minutes": 0,
                "total_duration_label": format_duration_minutes(0),
                "sessions": [],
            }
            topics_map[topic_key] = topic_entry
            subjects_map[subject.id]["topics"].append(topic_entry)

        net_minutes = _session_net_minutes(session)
        session_entry = {
            "id": session.id,
            "date": timezone.localtime(_session_reference_dt(session)).date(),
            "objective_text": session.objective_text,
            "objective_achieved": session.objective_achieved,
            "objective_achieved_label": OBJECTIVE_ACHIEVED_LABELS.get(
                session.objective_achieved, session.objective_achieved
            ),
            "objective_result": session.objective_result,
            "learning_note": session.learning_note,
            "next_step": session.next_step,
            "net_minutes": net_minutes,
            "net_duration_label": format_duration_minutes(net_minutes),
            "focus_score": session.focus_score,
        }

        topics_map[topic_key]["sessions"].append(session_entry)
        topics_map[topic_key]["total_net_minutes"] += net_minutes
        subjects_map[subject.id]["total_net_minutes"] += net_minutes

    for topic_entry in topics_map.values():
        topic_entry["total_duration_label"] = format_duration_minutes(
            topic_entry["total_net_minutes"]
        )

    for subject_entry in subjects_map.values():
        subject_entry["total_duration_label"] = format_duration_minutes(
            subject_entry["total_net_minutes"]
        )

    return list(subjects_map.values())


def _build_insight_summary(user, week_start: date) -> dict | None:
    insight = (
        StudyInsight.objects.filter(user=user, week_start=week_start)
        .order_by("-created_at")
        .first()
    )
    if not insight:
        return None
    return {
        "summary": insight.summary,
        "strengths": insight.strengths,
        "risks": insight.risks,
        "next_actions": insight.next_actions,
    }


def _build_cumulative_metrics(
    user,
    sessions: list[StudySession],
    end_dt: datetime | None = None,
    end_date_inclusive: date | None = None,
) -> dict:
    filtered_sessions = (
        [s for s in sessions if _session_reference_dt(s) < end_dt]
        if end_dt is not None
        else sessions
    )
    total_net_minutes = sum(_session_net_minutes(s) for s in filtered_sessions)

    day_qs = TaskDay.objects.filter(user=user)
    subject_qs = Subject.objects.filter(user=user, completed_at__isnull=False)
    topic_qs = Topic.objects.filter(subject__user=user, completed_at__isnull=False)

    if end_date_inclusive is not None:
        day_qs = day_qs.filter(date__lte=end_date_inclusive)
    if end_dt is not None:
        subject_qs = subject_qs.filter(completed_at__lt=end_dt)
        topic_qs = topic_qs.filter(completed_at__lt=end_dt)

    return {
        "total_net_minutes": total_net_minutes,
        "total_net_hours": round(total_net_minutes / 60, 2),
        "total_duration_label": format_duration_minutes(total_net_minutes),
        "completed_sessions": len(filtered_sessions),
        "study_days": day_qs.count(),
        "completed_subjects": subject_qs.count(),
        "completed_topics": topic_qs.count(),
    }


def build_weekly_review_markdown(review_context: dict) -> str:
    exec_summary = review_context["executive_summary"]
    plan_summary = review_context["weekly_plan_summary"]
    deliveries = review_context["deliveries"]
    cum_week = review_context["cumulative_until_week"]
    cum_all = review_context["cumulative_all_time"]
    dist = exec_summary["objective_distribution"]

    lines = [
        f"# Resumo Semanal de Estudos ({review_context['period_label']})",
        "",
        "## Resumo Executivo da Semana",
        f"- Tempo líquido estudado: {exec_summary['total_duration_label']}",
        f"- Dias estudados: {exec_summary['study_days']}",
        f"- Sessões concluídas: {exec_summary['completed_sessions']}",
        (
            "- Objetivos: "
            f"Sim ({dist['YES']}), Parcial ({dist['PARTIAL']}), "
            f"Não ({dist['NO']}), Pendente ({dist['PENDING']})"
        ),
        "",
        "## Planejado vs. Realizado (Weekly Plan)",
    ]

    if plan_summary["has_plan"]:
        lines.extend(
            [
                (
                    f"- Itens concluídos: {plan_summary['completed_items']}"
                    f"/{plan_summary['planned_items']}"
                    f" ({plan_summary['completion_rate']}%)"
                ),
                (
                    f"- Carga horária: {plan_summary['completed_duration_label']}"
                    f" / {plan_summary['planned_duration_label']}"
                ),
            ]
        )
    else:
        lines.append("- Nenhum plano semanal registrado para este período.")

    lines.extend(["", "## Entregas Concluídas"])
    if deliveries["total_deliveries"] == 0:
        lines.append("- Nenhuma matéria ou tópico concluído nesta semana.")
    else:
        for subject in deliveries["completed_subjects"]:
            summary = subject["completion_summary"] or "Sem resumo registrado."
            lines.append(f"- Matéria concluída: **{subject['name']}** — {summary}")
        for topic in deliveries["completed_topics"]:
            summary = topic["completion_summary"] or "Sem resumo registrado."
            lines.append(
                f"- Tópico concluído: **{topic['subject_name']} / {topic['name']}**"
                f" — {summary}"
            )

    lines.extend(["", "## Diário de Estudos e Aprendizados"])
    if not review_context["study_diary"]:
        lines.append("- Nenhuma sessão concluída nesta semana.")
    else:
        for subject in review_context["study_diary"]:
            lines.append(
                f"### {subject['subject_name']} ({subject['total_duration_label']})"
            )
            for topic in subject["topics"]:
                lines.append(
                    f"#### {topic['topic_name']} ({topic['total_duration_label']})"
                )
                for session in topic["sessions"]:
                    lines.append(
                        f"- [{session['date'].strftime('%d/%m')}] "
                        f"**{session['objective_text']}** "
                        f"({session['net_duration_label']} | "
                        f"Objetivo: {session['objective_achieved_label']})"
                    )
                    if session["objective_result"]:
                        lines.append(f"  - Resultado: {session['objective_result']}")
                    if session["learning_note"]:
                        lines.append(f"  - Aprendizado: {session['learning_note']}")
                    if session["next_step"]:
                        lines.append(f"  - Próximo passo: {session['next_step']}")

    insight = review_context["insight"]
    lines.extend(["", "## Insights da Semana"])
    if not insight:
        lines.append("- Nenhum insight gerado para esta semana.")
    else:
        lines.append(f"- Resumo: {insight['summary']}")
        if insight["strengths"]:
            lines.append(f"- Pontos fortes: {insight['strengths']}")
        if insight["risks"]:
            lines.append(f"- Riscos: {insight['risks']}")
        if insight["next_actions"]:
            lines.append(f"- Próximas ações: {insight['next_actions']}")

    lines.extend(
        [
            "",
            "## Métricas Cumulativas",
            (
                f"- Até esta semana: {cum_week['total_duration_label']}, "
                f"{cum_week['completed_sessions']} sessões, "
                f"{cum_week['study_days']} dias estudados, "
                f"{cum_week['completed_subjects']} matérias e "
                f"{cum_week['completed_topics']} tópicos concluídos."
            ),
            (
                f"- Histórico geral: {cum_all['total_duration_label']}, "
                f"{cum_all['completed_sessions']} sessões, "
                f"{cum_all['study_days']} dias estudados, "
                f"{cum_all['completed_subjects']} matérias e "
                f"{cum_all['completed_topics']} tópicos concluídos."
            ),
        ]
    )

    return "\n".join(lines)


def get_weekly_review_context(
    user,
    week_param: str | None = None,
    reference_date: date | None = None,
) -> dict:
    week_start = parse_review_week_param(week_param, reference_date=reference_date)
    week_end = week_start + timedelta(days=6)
    start_dt, end_dt = _week_datetime_bounds(week_start)

    all_sessions = _collect_user_completed_sessions(user)
    week_sessions = [
        s for s in all_sessions if start_dt <= _session_reference_dt(s) < end_dt
    ]

    study_days_count = TaskDay.objects.filter(
        user=user,
        date__gte=week_start,
        date__lte=week_end,
    ).count()

    executive_summary = _build_executive_summary(week_sessions, study_days_count)
    weekly_plan_summary = _build_weekly_plan_summary(user, week_start)
    deliveries = _build_deliveries(user, start_dt, end_dt)
    study_diary = _build_study_diary(week_sessions)
    insight = _build_insight_summary(user, week_start)
    cumulative_until_week = _build_cumulative_metrics(
        user,
        all_sessions,
        end_dt=end_dt,
        end_date_inclusive=week_end,
    )
    cumulative_all_time = _build_cumulative_metrics(user, all_sessions)
    available_weeks = get_available_review_weeks(user, reference_date=reference_date)

    has_activity = bool(
        week_sessions
        or study_days_count > 0
        or weekly_plan_summary["has_plan"]
        or deliveries["total_deliveries"] > 0
        or insight is not None
    )

    context = {
        "week_start": week_start,
        "week_end": week_end,
        "week_start_iso": week_start.isoformat(),
        "period_label": _format_period_label(week_start, week_end),
        "previous_week_iso": (week_start - timedelta(days=7)).isoformat(),
        "next_week_iso": (week_start + timedelta(days=7)).isoformat(),
        "available_weeks": available_weeks,
        "has_activity": has_activity,
        "executive_summary": executive_summary,
        "weekly_plan_summary": weekly_plan_summary,
        "deliveries": deliveries,
        "study_diary": study_diary,
        "insight": insight,
        "cumulative_until_week": cumulative_until_week,
        "cumulative_all_time": cumulative_all_time,
    }
    context["markdown_summary"] = build_weekly_review_markdown(context)
    return context
