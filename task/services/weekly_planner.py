import logging
from dataclasses import dataclass
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db import models, transaction

from task.ai.prompts.weekly_planner import (
    WEEKLY_PLANNER_SYSTEM_PROMPT,
    build_weekly_planner_prompt,
    validate_weekly_planner_response,
)
from task.ai.providers import AIProviderError, get_ai_provider
from task.models import Topic, WeeklyPlan, WeeklyPlanItem

from .insights import get_week_bounds

logger = logging.getLogger(__name__)

MIN_SESSION_MINUTES = 15
DEFAULT_WEEKDAY_MINUTES = 60
MIN_HIGH_PRIORITY_BUDGET_MINUTES = 30
WEEKDAY_COUNT = 5
DAYS_IN_WEEK = 7


def get_user_pending_topics(user):
    return (
        Topic.objects.filter(
            subject__user=user,
            is_active=True,
            subject__is_active=True,
            completed_at__isnull=True,
            subject__completed_at__isnull=True,
        )
        .select_related("subject")
        .order_by(
            models.Case(
                models.When(priority=Topic.Priority.HIGH, then=0),
                models.When(priority=Topic.Priority.MEDIUM, then=1),
                models.When(priority=Topic.Priority.LOW, then=2),
                default=1,
            ),
            "subject__name",
            "name",
        )
    )


@dataclass(frozen=True)
class PlannerContext:
    user: User
    week_start: date
    week_end: date
    topics: list
    high_priority_topics: list
    other_topics: list
    weekday_minutes: int
    weekend_minutes: int

    @property
    def has_topics(self):
        return bool(self.topics)

    @property
    def valid_topic_ids(self):
        return {topic.id for topic in self.topics}


def build_planner_context(user, week_start=None):
    if week_start is None:
        resolved_start, resolved_end = get_week_bounds()
    else:
        resolved_start = week_start
        resolved_end = week_start + timedelta(days=6)

    pending_topics = list(get_user_pending_topics(user))
    high_topics = [t for t in pending_topics if t.priority == Topic.Priority.HIGH]
    other_topics = [t for t in pending_topics if t.priority != Topic.Priority.HIGH]

    weekday_minutes = DEFAULT_WEEKDAY_MINUTES
    weekend_minutes = DEFAULT_WEEKDAY_MINUTES
    if hasattr(user, "profile"):
        weekday_minutes = user.profile.daily_study_minutes_weekday
        weekend_minutes = user.profile.daily_study_minutes_weekend

    return PlannerContext(
        user=user,
        week_start=resolved_start,
        week_end=resolved_end,
        topics=pending_topics,
        high_priority_topics=high_topics,
        other_topics=other_topics,
        weekday_minutes=weekday_minutes,
        weekend_minutes=weekend_minutes,
    )


def _resolve_day_budgets(context: PlannerContext) -> dict[int, int]:
    budgets = {
        day: (
            context.weekday_minutes if day < WEEKDAY_COUNT else context.weekend_minutes
        )
        for day in range(DAYS_IN_WEEK)
    }
    available = {
        day: budget for day, budget in budgets.items() if budget >= MIN_SESSION_MINUTES
    }
    if available:
        return available
    return {day: DEFAULT_WEEKDAY_MINUTES for day in range(WEEKDAY_COUNT)}


def _make_plan_item(day: int, topic_id: int, duration_minutes: int, order: int) -> dict:
    return {
        "day_of_week": day,
        "topic_id": topic_id,
        "duration_minutes": duration_minutes,
        "order": order,
    }


def _build_day_items(
    day: int,
    budget: int,
    context: PlannerContext,
    other_index: int,
) -> tuple[list[dict], int]:
    items = []
    remaining_budget = budget
    order = 1
    total_other = len(context.other_topics)

    if context.high_priority_topics:
        target_high_budget = (
            budget
            if total_other == 0
            else max(MIN_HIGH_PRIORITY_BUDGET_MINUTES, (budget * 2) // 3)
        )
        high_duration = max(
            MIN_SESSION_MINUTES,
            target_high_budget // len(context.high_priority_topics),
        )
        for high_topic in context.high_priority_topics:
            if remaining_budget < MIN_SESSION_MINUTES:
                break
            session_time = min(high_duration, remaining_budget)
            items.append(_make_plan_item(day, high_topic.id, session_time, order))
            order += 1
            remaining_budget -= session_time

    if total_other > 0 and remaining_budget >= MIN_SESSION_MINUTES:
        topic = context.other_topics[other_index % total_other]
        other_index += 1
        items.append(_make_plan_item(day, topic.id, remaining_budget, order))

    return items, other_index


def build_deterministic_weekly_plan(context):
    day_budgets = _resolve_day_budgets(context)
    items = []
    other_index = 0

    for day, budget in day_budgets.items():
        day_items, other_index = _build_day_items(day, budget, context, other_index)
        items.extend(day_items)

    return items


def can_reuse_previous_plan(user, previous_plan, current_topics):
    if not previous_plan:
        return False
    previous_items = list(previous_plan.items.all())
    if not previous_items:
        return False

    previous_topic_ids = {item.topic_id for item in previous_items}
    current_topic_ids = {t.id for t in current_topics}

    return previous_topic_ids == current_topic_ids


def replicate_weekly_plan(previous_plan, new_week_start):
    week_end = new_week_start + timedelta(days=6)
    with transaction.atomic():
        plan, _ = WeeklyPlan.objects.get_or_create(
            user=previous_plan.user,
            week_start=new_week_start,
            defaults={"week_end": week_end},
        )
        plan.items.all().delete()
        new_items = [
            WeeklyPlanItem(
                plan=plan,
                day_of_week=item.day_of_week,
                topic_id=item.topic_id,
                duration_minutes=item.duration_minutes,
                order=item.order,
                is_completed=False,
                completed_at=None,
            )
            for item in previous_plan.items.all()
        ]
        WeeklyPlanItem.objects.bulk_create(new_items)
        return plan


def try_reuse_previous_plan(context, force_refresh=False):
    if force_refresh:
        return None
    previous_week_start = context.week_start - timedelta(days=7)
    previous_plan = (
        WeeklyPlan.objects.filter(user=context.user, week_start=previous_week_start)
        .prefetch_related("items")
        .first()
    )
    if can_reuse_previous_plan(context.user, previous_plan, context.topics):
        return replicate_weekly_plan(previous_plan, context.week_start)
    return None


def try_generate_with_ai(context):
    topics_payload = [
        {
            "id": t.id,
            "name": t.name,
            "subject": t.subject.name,
            "priority": t.priority,
        }
        for t in context.topics
    ]
    prompt_content = build_weekly_planner_prompt(
        username=context.user.username,
        topics_payload=topics_payload,
        weekday_minutes=context.weekday_minutes,
        weekend_minutes=context.weekend_minutes,
        week_start=context.week_start,
        week_end=context.week_end,
    )
    try:
        provider = get_ai_provider()
        messages = [
            {"role": "system", "content": WEEKLY_PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt_content},
        ]
        response_json = provider.generate_json(messages)
        return validate_weekly_planner_response(response_json, context.valid_topic_ids)
    except (AIProviderError, ValueError) as exc:
        logger.warning(
            "Weekly planner AI generation failed for user_id=%s, "
            "falling back to deterministic plan: %s",
            context.user.id,
            exc,
        )
        return None


def persist_weekly_plan(context, items_data):
    with transaction.atomic():
        plan, _ = WeeklyPlan.objects.get_or_create(
            user=context.user,
            week_start=context.week_start,
            defaults={"week_end": context.week_end},
        )
        plan.items.all().delete()
        plan_items = [
            WeeklyPlanItem(
                plan=plan,
                day_of_week=item["day_of_week"],
                topic_id=item["topic_id"],
                duration_minutes=item["duration_minutes"],
                order=item.get("order", 0),
            )
            for item in items_data
        ]
        WeeklyPlanItem.objects.bulk_create(plan_items)
        return plan


def generate_weekly_plan_with_status(user, week_start=None, force_refresh=False):
    context = build_planner_context(user, week_start)
    if not context.has_topics:
        return None, False

    if not force_refresh:
        existing_plan = WeeklyPlan.objects.filter(
            user=user, week_start=context.week_start
        ).first()
        if existing_plan and existing_plan.items.exists():
            return existing_plan, False

    reused_plan = try_reuse_previous_plan(context, force_refresh)
    if reused_plan:
        return reused_plan, True

    items_data = try_generate_with_ai(context) or build_deterministic_weekly_plan(
        context
    )
    return persist_weekly_plan(context, items_data), True


def generate_weekly_plan_with_ai(user, week_start=None, force_refresh=False):
    plan, _ = generate_weekly_plan_with_status(
        user, week_start=week_start, force_refresh=force_refresh
    )
    return plan
