import logging
import smtplib
from datetime import date, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from celery import shared_task
from django.conf import settings
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.utils import timezone

from utils.email import send_email_message

from .ai.providers import AIProviderError
from .models import DailyReminderLog, StudySession, TaskDay, WeeklyPlan
from .services import (
    generate_weekly_insight_for_user,
    generate_weekly_plan_with_status,
    generate_weekly_review_narrative,
    get_week_bounds,
)

logger = logging.getLogger(__name__)


def _get_user_localdate(user):
    profile = getattr(user, "profile", None)
    tz_name = getattr(profile, "timezone", "") if profile else ""
    if tz_name:
        try:
            return timezone.localdate(timezone=ZoneInfo(tz_name))
        except (ZoneInfoNotFoundError, ValueError):
            pass
    return timezone.localdate()


def _parse_reference_date(reference_date):
    if reference_date is None:
        return None
    if isinstance(reference_date, str):
        return date.fromisoformat(reference_date)
    return reference_date


@shared_task
def send_daily_reminders():
    today = timezone.localdate()
    users_studied_today = TaskDay.objects.filter(date=today).values_list(
        "user_id", flat=True
    )
    users_reminded_today = DailyReminderLog.objects.filter(date=today).values_list(
        "user_id", flat=True
    )
    target_users = (
        User.objects.filter(is_active=True)
        .exclude(id__in=users_studied_today)
        .exclude(id__in=users_reminded_today)
    )
    count = 0
    for user in target_users:
        if not user.email:
            continue
        process_user_reminder.delay(user.id)
        count += 1
    logger.info(
        f"[LEMBRETE] Lembretes processados para {count} usuários na data {today}."
    )
    return count


@shared_task(
    bind=True,
    autoretry_for=(OSError, smtplib.SMTPException),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def process_user_reminder(self, user_id):
    try:
        user = User.objects.select_related("profile").get(id=user_id)
    except User.DoesNotExist:
        return

    if not user.email:
        return

    today = _get_user_localdate(user)
    if TaskDay.objects.filter(user=user, date=today).exists():
        return

    log, created = DailyReminderLog.objects.get_or_create(user=user, date=today)
    if not created:
        return

    context = {"user": user, "base_url": settings.BASE_URL}
    subject = render_to_string("emails/daily_reminder_subject.txt", context).strip()
    body = render_to_string("emails/daily_reminder_body.txt", context)
    html_email = render_to_string("emails/daily_reminder_body.html", context)

    try:
        send_email_message(
            subject=subject,
            body=body,
            to_email=user.email,
            html_email=html_email,
            log_prefix="[LEMBRETE]",
        )
    except Exception:
        log.delete()
        raise


@shared_task(
    bind=True,
    autoretry_for=(AIProviderError, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def generate_weekly_insight_for_user_task(self, user_id, reference_date=None):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return None
    parsed_date = _parse_reference_date(reference_date)
    insight = generate_weekly_insight_for_user(user, reference_date=parsed_date)
    return insight.id


@shared_task
def generate_weekly_study_insights():
    reference_date = timezone.localdate() - timedelta(days=1)
    week_start, week_end = get_week_bounds(reference_date)
    user_ids = list(
        User.objects.filter(
            study_sessions__start_time__date__gte=week_start,
            study_sessions__start_time__date__lte=week_end,
            study_sessions__status=StudySession.Status.COMPLETED,
            study_sessions__end_time__isnull=False,
        )
        .values_list("id", flat=True)
        .distinct()
    )
    ref_iso = reference_date.isoformat()
    for user_id in user_ids:
        generate_weekly_insight_for_user_task.delay(user_id, ref_iso)
    logger.info(f"[INSIGHTS] Insights semanais enfileirados: {len(user_ids)}")
    return len(user_ids)


@shared_task(
    bind=True,
    autoretry_for=(AIProviderError, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def generate_weekly_review_for_user_task(self, user_id, week_start_iso=None):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return None
    parsed_date = _parse_reference_date(week_start_iso)
    review = generate_weekly_review_narrative(user, week_start=parsed_date)
    return review.id


@shared_task
def generate_weekly_study_reviews():
    reference_date = timezone.localdate() - timedelta(days=1)
    week_start, week_end = get_week_bounds(reference_date)
    user_ids = list(
        User.objects.filter(
            study_sessions__start_time__date__gte=week_start,
            study_sessions__start_time__date__lte=week_end,
            study_sessions__status=StudySession.Status.COMPLETED,
            study_sessions__end_time__isnull=False,
        )
        .values_list("id", flat=True)
        .distinct()
    )
    week_iso = week_start.isoformat()
    for user_id in user_ids:
        generate_weekly_review_for_user_task.delay(user_id, week_iso)
    logger.info(f"[WEEKLY_REVIEW] Resumos semanais enfileirados: {len(user_ids)}")
    return len(user_ids)


@shared_task(
    bind=True,
    autoretry_for=(OSError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def generate_weekly_plan_for_user_task(self, user_id, reference_date=None):
    try:
        user = User.objects.select_related("profile").get(id=user_id)
    except User.DoesNotExist:
        return False

    parsed_date = _parse_reference_date(reference_date)
    try:
        plan, created = generate_weekly_plan_with_status(
            user, week_start=parsed_date, force_refresh=False
        )
        if plan and created:
            if user.email:
                send_weekly_plan_email.delay(
                    user.id, plan_id=getattr(plan, "id", None), status="success"
                )
            return True
        if plan and not created:
            return False
        if user.email:
            send_weekly_plan_email.delay(user.id, plan_id=None, status="failure")
        return False
    except Exception as exc:
        logger.error(f"[PLANNER] Erro ao gerar plano para {user.username}: {exc}")
        if user.email:
            send_weekly_plan_email.delay(user.id, plan_id=None, status="failure")
        return False


@shared_task
def generate_weekly_plans(reference_date=None):
    user_ids = list(
        User.objects.filter(
            is_active=True,
            subjects__is_active=True,
            subjects__completed_at__isnull=True,
            subjects__topics__is_active=True,
            subjects__topics__completed_at__isnull=True,
        )
        .values_list("id", flat=True)
        .distinct()
    )
    parsed_date = _parse_reference_date(reference_date)
    ref_iso = parsed_date.isoformat() if parsed_date else None
    for user_id in user_ids:
        generate_weekly_plan_for_user_task.delay(user_id, ref_iso)

    logger.info(f"[PLANNER] Planos semanais enfileirados: {len(user_ids)}")
    return len(user_ids)


@shared_task(
    bind=True,
    autoretry_for=(OSError, smtplib.SMTPException),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_weekly_plan_email(self, user_id, plan_id=None, status="success"):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return

    if not user.email:
        return

    plan = None
    if plan_id:
        try:
            plan = WeeklyPlan.objects.get(id=plan_id)
        except WeeklyPlan.DoesNotExist:
            plan = None

    context = {
        "user": user,
        "plan": plan,
        "base_url": settings.BASE_URL,
    }

    if status == "success":
        subject_template = "emails/weekly_plan_success_subject.txt"
        body_template = "emails/weekly_plan_success_body.txt"
        html_template = "emails/weekly_plan_success_body.html"
    else:
        subject_template = "emails/weekly_plan_failure_subject.txt"
        body_template = "emails/weekly_plan_failure_body.txt"
        html_template = "emails/weekly_plan_failure_body.html"

    subject = render_to_string(subject_template, context).strip()
    body = render_to_string(body_template, context)
    html_email = render_to_string(html_template, context)

    send_email_message(
        subject=subject,
        body=body,
        to_email=user.email,
        html_email=html_email,
        log_prefix=f"[PLANNER_EMAIL] ({status})",
    )
