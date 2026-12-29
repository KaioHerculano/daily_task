from datetime import timedelta

from django.db.models import Max, Prefetch, Q
from django.utils import timezone

from task.models import StudyInsight, StudySession, Subject, Topic

from .analytics import (
    get_calendar_data,
    get_monthly_chart_data,
    get_streak_data,
    get_weekly_chart_data,
    get_weekly_goal_data,
    get_weekly_net_time,
)
from .sessions import ACTIVE_SESSION_STATUSES
from .weekly_plan import get_weekly_plan_context


def get_delayed_topics(user):
    cutoff = timezone.now() - timedelta(days=7)
    return (
        Topic.objects.filter(
            subject__user=user,
            is_active=True,
            subject__is_active=True,
            completed_at__isnull=True,
            subject__completed_at__isnull=True,
        )
        .annotate(
            last_completed_session=Max(
                "sessions__end_time",
                filter=Q(sessions__status=StudySession.Status.COMPLETED),
            )
        )
        .filter(
            Q(last_completed_session__lt=cutoff)
            | Q(last_completed_session__isnull=True)
        )
        .select_related("subject")
        .order_by("subject__name", "name")[:8]
    )


def get_latest_insight(user):
    return StudyInsight.objects.filter(user=user).first()


def get_active_subjects_with_topics(user):
    active_topics = Topic.objects.filter(is_active=True, completed_at__isnull=True)
    return Subject.objects.filter(
        user=user,
        is_active=True,
        completed_at__isnull=True,
    ).prefetch_related(Prefetch("topics", queryset=active_topics))


def get_active_study_session(user):
    return StudySession.objects.filter(
        user=user,
        status__in=ACTIVE_SESSION_STATUSES,
    ).first()


def get_study_dashboard_context(
    user, month=None, year=None, start_year=None, end_year=None
):
    context = {}
    context.update(get_weekly_chart_data(user))
    context.update(get_calendar_data(user, month=month, year=year))
    context.update(
        get_monthly_chart_data(user, start_year=start_year, end_year=end_year)
    )
    context.update(get_streak_data(user))
    context.update(get_weekly_goal_data(user))
    context.update(get_weekly_net_time(user))
    context.update(get_weekly_plan_context(user))
    context["delayed_topics"] = get_delayed_topics(user)
    context["latest_insight"] = get_latest_insight(user)
    context["subjects"] = get_active_subjects_with_topics(user)
    context["active_session"] = get_active_study_session(user)
    context["today"] = timezone.localdate().isoformat()
    return context


def get_completed_studies_context(user):
    completed_topic_queryset = Topic.objects.filter(
        subject__user=user,
        is_active=True,
        completed_at__isnull=False,
    )
    completed_topics = (
        completed_topic_queryset.select_related("subject")
        .prefetch_related(
            Prefetch(
                "sessions",
                queryset=StudySession.objects.filter(
                    user=user, status=StudySession.Status.COMPLETED
                )
                .prefetch_related("pauses")
                .order_by("-end_time"),
            )
        )
        .order_by("-completed_at", "subject__name", "name")
    )
    completed_subject_queryset = Subject.objects.filter(
        user=user,
        is_active=True,
        completed_at__isnull=False,
    )
    completed_subjects = completed_subject_queryset.prefetch_related(
        Prefetch(
            "topics",
            queryset=Topic.objects.filter(is_active=True).order_by("name"),
        )
    ).order_by("-completed_at", "name")
    return {
        "completed_topics": completed_topics,
        "completed_subjects": completed_subjects,
        "completed_topic_count": completed_topic_queryset.count(),
        "completed_subject_count": completed_subject_queryset.count(),
        "completed_session_count": StudySession.objects.filter(
            user=user,
            topic__in=completed_topic_queryset,
            status=StudySession.Status.COMPLETED,
        ).count(),
    }
