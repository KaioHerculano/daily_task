import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from task.ai.providers import AIProviderError, get_ai_provider
from task.models import StudyInsight, StudySession
from task.services.weekly_review import (
    _build_deliveries,
    _build_weekly_plan_summary,
    _week_datetime_bounds,
)


def get_week_bounds(reference_date=None):
    today = reference_date or timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


def _normalize_insight_field(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        )
    return str(value).strip()


def build_weekly_study_payload(user, week_start, week_end):
    sessions = (
        StudySession.objects.filter(
            user=user,
            start_time__date__gte=week_start,
            start_time__date__lte=week_end,
            status=StudySession.Status.COMPLETED,
            end_time__isnull=False,
        )
        .select_related("topic", "topic__subject")
        .prefetch_related("pauses")
        .order_by("start_time")
    )
    return [
        {
            "subject": session.topic.subject.name,
            "topic": session.topic.name,
            "date": timezone.localtime(session.start_time).date().isoformat(),
            "net_minutes": round(session.net_time.total_seconds() / 60),
            "objective": session.objective_text,
            "objective_achieved": session.objective_achieved,
            "objective_result": session.objective_result,
            "learning_note": session.learning_note,
            "next_step": session.next_step,
        }
        for session in sessions
    ]


def build_insight_prompt(
    user, payload, week_start, week_end, deliveries=None, weekly_plan_summary=None
):
    prompt_payload = {
        "role": "study_mentor",
        "language": "pt-BR",
        "student": user.username,
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "sessions": payload,
        "response_schema": {
            "summary": "string",
            "strengths": "string",
            "risks": "string",
            "next_actions": "string",
        },
    }
    if deliveries is not None:
        prompt_payload["deliveries"] = {
            "completed_subjects": [
                {
                    "name": item["name"],
                    "completion_summary": item["completion_summary"],
                }
                for item in deliveries.get("completed_subjects", [])
            ],
            "completed_topics": [
                {
                    "subject_name": item["subject_name"],
                    "name": item["name"],
                    "completion_summary": item["completion_summary"],
                }
                for item in deliveries.get("completed_topics", [])
            ],
        }
    if weekly_plan_summary is not None:
        prompt_payload["weekly_plan"] = {
            "has_plan": weekly_plan_summary.get("has_plan", False),
            "planned_items": weekly_plan_summary.get("planned_items", 0),
            "completed_items": weekly_plan_summary.get("completed_items", 0),
            "planned_minutes": weekly_plan_summary.get("planned_minutes", 0),
            "completed_minutes": weekly_plan_summary.get("completed_minutes", 0),
            "completion_rate": weekly_plan_summary.get("completion_rate", 0),
        }
    return json.dumps(prompt_payload, ensure_ascii=False)


def generate_insight_json(prompt):
    system_prompt = (
        "Responda apenas com JSON válido no schema solicitado. "
        "Todos os campos retornados (summary, strengths, risks e next_actions) "
        "DEVEM ser escritos obrigatoriamente em português do Brasil (pt-BR), "
        "com acentuação correta, mesmo quando nomes de matérias, tópicos ou "
        "termos técnicos estiverem em inglês. "
        "No campo 'summary', gere uma síntese completa e objetiva do que foi "
        "estudado na semana, das entregas concluídas, do andamento frente ao "
        "plano semanal e dos próximos passos. "
        "Não invente problemas nem 'encha linguiça'. "
        "Se não houver problemas, gargalos ou riscos estruturais reais "
        "identificados na semana, "
        "você DEVE retornar o campo 'risks' estritamente como uma string vazia ('')."
    )
    return get_ai_provider().generate_json(
        [
            {
                "role": "system",
                "content": system_prompt,
            },
            {"role": "user", "content": prompt},
        ]
    )


def generate_weekly_insight_for_user(user, reference_date=None):
    week_start, week_end = get_week_bounds(reference_date)
    start_dt, end_dt = _week_datetime_bounds(week_start)
    payload = build_weekly_study_payload(user, week_start, week_end)
    deliveries = _build_deliveries(user, start_dt, end_dt)
    weekly_plan_summary = _build_weekly_plan_summary(user, week_start)
    prompt = build_insight_prompt(
        user,
        payload,
        week_start,
        week_end,
        deliveries=deliveries,
        weekly_plan_summary=weekly_plan_summary,
    )
    insight_data = generate_insight_json(prompt)
    if not isinstance(insight_data, dict):
        raise AIProviderError("AI insight response must be a JSON object.")

    summary = _normalize_insight_field(insight_data.get("summary"))
    if not summary:
        raise AIProviderError("AI insight response is missing a non-empty summary.")

    strengths = _normalize_insight_field(insight_data.get("strengths"))
    risks = _normalize_insight_field(insight_data.get("risks"))
    next_actions = _normalize_insight_field(insight_data.get("next_actions"))

    insight, _ = StudyInsight.objects.update_or_create(
        user=user,
        week_start=week_start,
        week_end=week_end,
        defaults={
            "summary": summary,
            "strengths": strengths,
            "risks": risks,
            "next_actions": next_actions,
        },
    )
    return insight


def generate_weekly_insights(reference_date=None):
    week_start, week_end = get_week_bounds(reference_date)
    users = User.objects.filter(
        study_sessions__start_time__date__gte=week_start,
        study_sessions__start_time__date__lte=week_end,
        study_sessions__status=StudySession.Status.COMPLETED,
        study_sessions__end_time__isnull=False,
    ).distinct()
    return [generate_weekly_insight_for_user(user, reference_date) for user in users]
