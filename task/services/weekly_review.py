import json
import re
from collections import Counter
from datetime import date, datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce, TruncWeek
from django.template.loader import render_to_string
from django.utils import timezone

from task.ai.providers import AIProviderError, get_ai_provider
from task.models import (
    StudyInsight,
    StudySession,
    Subject,
    TaskDay,
    Topic,
    WeeklyPlan,
    WeeklyStudyReview,
)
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


def _to_week_start_date(value: date | datetime) -> date:
    if isinstance(value, datetime):
        local_dt = timezone.localtime(value) if timezone.is_aware(value) else value
        return normalize_week_start(local_dt.date())
    return normalize_week_start(value)


def get_available_review_weeks(user) -> list[dict]:
    week_querysets = [
        StudySession.objects.filter(
            user=user, status=StudySession.Status.COMPLETED
        ).annotate(week=TruncWeek(Coalesce("end_time", "start_time"))),
        TaskDay.objects.filter(user=user).annotate(week=TruncWeek("date")),
        Topic.objects.filter(subject__user=user, completed_at__isnull=False).annotate(
            week=TruncWeek("completed_at")
        ),
        Subject.objects.filter(user=user, completed_at__isnull=False).annotate(
            week=TruncWeek("completed_at")
        ),
        WeeklyPlan.objects.filter(user=user).annotate(week=TruncWeek("week_start")),
        StudyInsight.objects.filter(user=user).annotate(week=TruncWeek("week_start")),
        WeeklyStudyReview.objects.filter(user=user).annotate(
            week=TruncWeek("week_start")
        ),
    ]

    week_starts = {
        _to_week_start_date(week_value)
        for queryset in week_querysets
        for week_value in queryset.values_list("week", flat=True).distinct()
        if week_value is not None
    }

    return [
        {
            "week_start": ws,
            "week_end": ws + timedelta(days=6),
            "iso_week_start": ws.isoformat(),
            "label": _format_period_label(ws, ws + timedelta(days=6)),
        }
        for ws in sorted(week_starts, reverse=True)
    ]


def _build_executive_summary(
    week_sessions: list[StudySession], study_days_count: int
) -> dict:
    total_net_minutes = sum(_session_net_minutes(s) for s in week_sessions)
    counts = Counter(s.objective_achieved for s in week_sessions)
    distribution = {
        choice: counts.get(choice, 0) for choice in OBJECTIVE_ACHIEVED_LABELS
    }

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
        WeeklyPlan.objects.filter(user=user, week_start=week_start).only("id").first()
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

    stats = plan.items.aggregate(
        planned_items=Count("id"),
        completed_items=Count("id", filter=Q(is_completed=True)),
        planned_minutes=Coalesce(Sum("duration_minutes"), 0),
        completed_minutes=Coalesce(
            Sum("duration_minutes", filter=Q(is_completed=True)), 0
        ),
    )
    planned_items = stats["planned_items"]
    completed_items = stats["completed_items"]
    planned_minutes = stats["planned_minutes"]
    completed_minutes = stats["completed_minutes"]

    return {
        "has_plan": True,
        "planned_items": planned_items,
        "completed_items": completed_items,
        "planned_minutes": planned_minutes,
        "completed_minutes": completed_minutes,
        "planned_duration_label": format_duration_minutes(planned_minutes),
        "completed_duration_label": format_duration_minutes(completed_minutes),
        "completion_rate": (
            round((completed_items / planned_items) * 100) if planned_items else 0
        ),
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


def _serialize_diary_session(session: StudySession) -> dict:
    net_minutes = _session_net_minutes(session)
    return {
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


def _build_study_diary(week_sessions: list[StudySession]) -> list[dict]:
    subjects_map: dict[int, dict] = {}
    topics_map: dict[tuple[int, int], dict] = {}

    for session in week_sessions:
        topic = session.topic
        subject = topic.subject
        subject_entry = subjects_map.setdefault(
            subject.id,
            {
                "subject_id": subject.id,
                "subject_name": subject.name,
                "subject_color": subject.color,
                "total_net_minutes": 0,
                "topics": [],
            },
        )
        topic_entry = topics_map.setdefault(
            (subject.id, topic.id),
            {
                "topic_id": topic.id,
                "topic_name": topic.name,
                "total_net_minutes": 0,
                "sessions": [],
            },
        )
        if topic_entry not in subject_entry["topics"]:
            subject_entry["topics"].append(topic_entry)

        session_entry = _serialize_diary_session(session)
        topic_entry["sessions"].append(session_entry)
        topic_entry["total_net_minutes"] += session_entry["net_minutes"]
        subject_entry["total_net_minutes"] += session_entry["net_minutes"]

    for entry in [*topics_map.values(), *subjects_map.values()]:
        entry["total_duration_label"] = format_duration_minutes(
            entry["total_net_minutes"]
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


def _format_cumulative_dict(
    net_minutes: int,
    completed_sessions: int,
    study_days: int,
    completed_subjects: int,
    completed_topics: int,
) -> dict:
    return {
        "total_net_minutes": net_minutes,
        "total_net_hours": round(net_minutes / 60, 2),
        "total_duration_label": format_duration_minutes(net_minutes),
        "completed_sessions": completed_sessions,
        "study_days": study_days,
        "completed_subjects": completed_subjects,
        "completed_topics": completed_topics,
    }


def _build_cumulative_snapshots(
    user, end_dt: datetime, week_end: date
) -> tuple[dict, dict]:
    all_sessions = list(
        StudySession.objects.filter(user=user, status=StudySession.Status.COMPLETED)
        .only("id", "start_time", "end_time")
        .prefetch_related("pauses")
    )
    until_sessions = [s for s in all_sessions if _session_reference_dt(s) < end_dt]

    day_counts = TaskDay.objects.filter(user=user).aggregate(
        all_time=Count("id"),
        until_week=Count("id", filter=Q(date__lte=week_end)),
    )
    subject_counts = Subject.objects.filter(
        user=user, completed_at__isnull=False
    ).aggregate(
        all_time=Count("id"),
        until_week=Count("id", filter=Q(completed_at__lt=end_dt)),
    )
    topic_counts = Topic.objects.filter(
        subject__user=user, completed_at__isnull=False
    ).aggregate(
        all_time=Count("id"),
        until_week=Count("id", filter=Q(completed_at__lt=end_dt)),
    )

    cumulative_until_week = _format_cumulative_dict(
        net_minutes=sum(_session_net_minutes(s) for s in until_sessions),
        completed_sessions=len(until_sessions),
        study_days=day_counts["until_week"],
        completed_subjects=subject_counts["until_week"],
        completed_topics=topic_counts["until_week"],
    )
    cumulative_all_time = _format_cumulative_dict(
        net_minutes=sum(_session_net_minutes(s) for s in all_sessions),
        completed_sessions=len(all_sessions),
        study_days=day_counts["all_time"],
        completed_subjects=subject_counts["all_time"],
        completed_topics=topic_counts["all_time"],
    )
    return cumulative_until_week, cumulative_all_time


def _build_narrative_summary(
    saved_review: WeeklyStudyReview | None, review_context: dict
) -> tuple[str, str]:
    if saved_review and saved_review.narrative_summary.strip():
        return saved_review.narrative_summary.strip(), "ai"
    if review_context.get("has_activity"):
        rendered = render_to_string(
            "weekly_review/narrative_fallback.txt", review_context
        )
        return re.sub(r"\n{3,}", "\n\n", rendered).strip(), "fallback"
    return "", "empty"


def build_weekly_review_ai_prompt(user, review_context: dict) -> str:
    diary_payload = [
        {
            "subject": subject["subject_name"],
            "duration": subject["total_duration_label"],
            "topics": [
                {
                    "topic": topic["topic_name"],
                    "duration": topic["total_duration_label"],
                    "sessions": [
                        {
                            "date": session["date"].isoformat(),
                            "objective": session["objective_text"],
                            "achieved": session["objective_achieved_label"],
                            "duration": session["net_duration_label"],
                            "result": session["objective_result"],
                            "learning_note": session["learning_note"],
                            "next_step": session["next_step"],
                        }
                        for session in topic["sessions"]
                    ],
                }
                for topic in subject["topics"]
            ],
        }
        for subject in review_context["study_diary"]
    ]
    payload = {
        "role": "weekly_study_chronicler",
        "language": "pt-BR",
        "tone": "impersonal",
        "student": user.username,
        "period": review_context["period_label"],
        "executive_summary": review_context["executive_summary"],
        "weekly_plan": review_context["weekly_plan_summary"],
        "deliveries": {
            "completed_subjects": [
                {
                    "name": s["name"],
                    "completion_summary": s["completion_summary"],
                }
                for s in review_context["deliveries"]["completed_subjects"]
            ],
            "completed_topics": [
                {
                    "subject_name": t["subject_name"],
                    "name": t["name"],
                    "completion_summary": t["completion_summary"],
                }
                for t in review_context["deliveries"]["completed_topics"]
            ],
        },
        "study_diary": diary_payload,
        "cumulative_until_week": review_context["cumulative_until_week"],
        "response_schema": {
            "narrative_summary": "string",
        },
    }
    return json.dumps(payload, ensure_ascii=False)


def generate_weekly_review_narrative(
    user, week_start: date | None = None
) -> WeeklyStudyReview:
    target_week_start = (
        normalize_week_start(week_start)
        if week_start is not None
        else get_default_review_week_start()
    )
    review_context = get_weekly_review_context(
        user, week_param=target_week_start.isoformat()
    )
    prompt = build_weekly_review_ai_prompt(user, review_context)
    system_prompt = (
        "Responda apenas com JSON válido no schema solicitado "
        "({'narrative_summary': '...'}). "
        "O texto DEVE ser escrito obrigatoriamente em português do Brasil "
        "(pt-BR), com acentuação correta e em tom impessoal (sem usar primeira "
        "pessoa), mesmo quando nomes de matérias, tópicos ou termos técnicos "
        "estiverem em inglês. "
        "No campo 'narrative_summary', redija um resumo detalhado em texto "
        "corrido de 3 a 5 parágrafos coesos separados por linha em branco, sem "
        "listas com marcadores e sem títulos Markdown, consolidando tudo o que "
        "foi estudado na semana (matérias, tópicos, resultados e aprendizados), "
        "as entregas concluídas, o andamento frente ao plano semanal e os "
        "próximos passos registrados."
    )
    response_data = get_ai_provider().generate_json(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
    )
    if not isinstance(response_data, dict):
        raise AIProviderError("AI weekly review response must be a JSON object.")

    narrative = str(response_data.get("narrative_summary") or "").strip()
    if not narrative:
        raise AIProviderError(
            "AI weekly review response is missing a non-empty narrative_summary."
        )

    review, _ = WeeklyStudyReview.objects.update_or_create(
        user=user,
        week_start=review_context["week_start"],
        defaults={
            "week_end": review_context["week_end"],
            "narrative_summary": narrative,
        },
    )
    return review


def build_weekly_review_markdown(review_context: dict) -> str:
    rendered = render_to_string("weekly_review/summary.md", review_context)
    return re.sub(r"\n{3,}", "\n\n", rendered).strip()


def get_weekly_review_context(
    user,
    week_param: str | None = None,
    reference_date: date | None = None,
) -> dict:
    week_start = parse_review_week_param(week_param, reference_date=reference_date)
    week_end = week_start + timedelta(days=6)
    start_dt, end_dt = _week_datetime_bounds(week_start)

    week_sessions = list(
        StudySession.objects.filter(
            user=user,
            status=StudySession.Status.COMPLETED,
        )
        .annotate(ref_dt=Coalesce("end_time", "start_time"))
        .filter(ref_dt__gte=start_dt, ref_dt__lt=end_dt)
        .select_related("topic__subject")
        .prefetch_related("pauses")
        .order_by("start_time", "id")
    )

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
    saved_review = (
        WeeklyStudyReview.objects.filter(user=user, week_start=week_start)
        .only("narrative_summary")
        .first()
    )
    cumulative_until_week, cumulative_all_time = _build_cumulative_snapshots(
        user, end_dt=end_dt, week_end=week_end
    )
    available_weeks = get_available_review_weeks(user)

    has_activity = bool(
        week_sessions
        or study_days_count > 0
        or weekly_plan_summary["has_plan"]
        or deliveries["total_deliveries"] > 0
        or insight is not None
        or saved_review is not None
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
    narrative_summary, narrative_source = _build_narrative_summary(
        saved_review, context
    )
    context["narrative_summary"] = narrative_summary
    context["narrative_source"] = narrative_source
    context["markdown_summary"] = build_weekly_review_markdown(context)
    return context
