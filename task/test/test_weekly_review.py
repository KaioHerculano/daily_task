from datetime import date, datetime, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from task.models import (
    SessionPause,
    StudyInsight,
    StudySession,
    Subject,
    TaskDay,
    Topic,
    WeeklyPlan,
    WeeklyPlanItem,
)
from task.services import (
    build_weekly_review_markdown,
    get_available_review_weeks,
    get_weekly_review_context,
    parse_review_week_param,
)


def _aware_dt(target_date: date, hour: int = 10, minute: int = 0) -> datetime:
    current_tz = timezone.get_current_timezone()
    return timezone.make_aware(
        datetime.combine(target_date, time(hour=hour, minute=minute)), current_tz
    )


class WeeklyReviewServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="review_user", password="password"
        )
        self.other_user = User.objects.create_user(
            username="other_review_user", password="password"
        )
        self.reference_monday = date(2026, 12, 28)
        self.prev_week_start = date(2026, 12, 21)
        self.older_week_start = date(2026, 12, 14)

        self.subject = Subject.objects.create(
            user=self.user,
            name="Python",
            color="#2563EB",
            is_active=False,
            completed_at=_aware_dt(date(2026, 12, 23), 18, 0),
            completion_summary="Fundamentos e async concluidos.",
        )
        self.topic = Topic.objects.create(
            subject=self.subject,
            name="Asyncio",
            priority=Topic.Priority.HIGH,
            is_active=False,
            completed_at=_aware_dt(date(2026, 12, 22), 16, 0),
            completion_summary="Event loop e tasks dominados.",
        )
        self.older_topic = Topic.objects.create(
            subject=self.subject,
            name="Decorators",
            priority=Topic.Priority.MEDIUM,
        )

        self.other_subject = Subject.objects.create(
            user=self.other_user, name="Java", color="#DC2626"
        )
        self.other_topic = Topic.objects.create(
            subject=self.other_subject, name="Streams"
        )

    def test_parse_review_week_param_defaults_and_fallbacks(self):
        self.assertEqual(
            parse_review_week_param(None, reference_date=self.reference_monday),
            self.prev_week_start,
        )
        self.assertEqual(
            parse_review_week_param("invalido", reference_date=self.reference_monday),
            self.prev_week_start,
        )
        self.assertEqual(
            parse_review_week_param("2026-12-17", reference_date=self.reference_monday),
            self.older_week_start,
        )

    def test_get_available_review_weeks_isolates_user_and_sorts_desc(self):
        StudySession.objects.create(
            user=self.user,
            topic=self.older_topic,
            objective_text="Estudar closures",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 15), 9, 0),
            end_time=_aware_dt(date(2026, 12, 15), 10, 0),
        )
        TaskDay.objects.create(user=self.user, date=date(2026, 12, 22))
        WeeklyPlan.objects.create(
            user=self.other_user,
            week_start=date(2026, 11, 30),
            week_end=date(2026, 12, 6),
        )
        StudySession.objects.create(
            user=self.other_user,
            topic=self.other_topic,
            objective_text="Sessao de outro usuario",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 11, 24), 9, 0),
            end_time=_aware_dt(date(2026, 11, 24), 10, 0),
        )

        weeks = get_available_review_weeks(self.user)
        iso_weeks = [w["iso_week_start"] for w in weeks]
        self.assertEqual(iso_weeks, ["2026-12-21", "2026-12-14"])

    def test_get_weekly_review_context_consolidates_week_and_cumulative_metrics(self):
        older_session = StudySession.objects.create(
            user=self.user,
            topic=self.older_topic,
            objective_text="Revisar wraps",
            objective_achieved=StudySession.ObjectiveAchieved.PARTIAL,
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 15), 9, 0),
            end_time=_aware_dt(date(2026, 12, 15), 9, 45),
        )
        TaskDay.objects.create(user=self.user, date=date(2026, 12, 15))

        prev_session = StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            objective_text="Implementar gather",
            objective_achieved=StudySession.ObjectiveAchieved.YES,
            objective_result="Concluido com exemplos",
            learning_note="TaskGroup facilita cancelamento",
            next_step="Aplicar em cliente HTTP",
            focus_score=5,
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 22), 14, 0),
            end_time=_aware_dt(date(2026, 12, 22), 15, 30),
        )
        SessionPause.objects.create(
            session=prev_session,
            pause_start=_aware_dt(date(2026, 12, 22), 14, 30),
            pause_end=_aware_dt(date(2026, 12, 22), 14, 45),
        )
        TaskDay.objects.create(user=self.user, date=date(2026, 12, 22))

        future_session = StudySession.objects.create(
            user=self.user,
            topic=self.older_topic,
            objective_text="Sessao da semana seguinte",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 28), 8, 0),
            end_time=_aware_dt(date(2026, 12, 28), 9, 0),
        )
        TaskDay.objects.create(user=self.user, date=date(2026, 12, 28))

        plan = WeeklyPlan.objects.create(
            user=self.user,
            week_start=self.prev_week_start,
            week_end=date(2026, 12, 27),
        )
        WeeklyPlanItem.objects.create(
            plan=plan,
            day_of_week=1,
            topic=self.topic,
            duration_minutes=60,
            is_completed=True,
            order=1,
        )
        WeeklyPlanItem.objects.create(
            plan=plan,
            day_of_week=3,
            topic=self.older_topic,
            duration_minutes=30,
            is_completed=False,
            order=2,
        )

        StudyInsight.objects.create(
            user=self.user,
            week_start=self.prev_week_start,
            week_end=date(2026, 12, 27),
            summary="Boa constancia na semana.",
            strengths="Foco alto em Asyncio.",
            risks="Deixar revisao acumular.",
            next_actions="Praticar testes assincronos.",
        )

        StudySession.objects.create(
            user=self.other_user,
            topic=self.other_topic,
            objective_text="Nao deve vazar",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 22), 10, 0),
            end_time=_aware_dt(date(2026, 12, 22), 12, 0),
        )

        context = get_weekly_review_context(
            self.user,
            reference_date=self.reference_monday,
        )

        self.assertEqual(context["week_start"], self.prev_week_start)
        self.assertTrue(context["has_activity"])
        self.assertEqual(context["executive_summary"]["total_net_minutes"], 75)
        self.assertEqual(context["executive_summary"]["study_days"], 1)
        self.assertEqual(context["executive_summary"]["completed_sessions"], 1)
        self.assertEqual(
            context["executive_summary"]["objective_distribution"]["YES"], 1
        )

        self.assertTrue(context["weekly_plan_summary"]["has_plan"])
        self.assertEqual(context["weekly_plan_summary"]["planned_items"], 2)
        self.assertEqual(context["weekly_plan_summary"]["completed_items"], 1)
        self.assertEqual(context["weekly_plan_summary"]["planned_minutes"], 90)
        self.assertEqual(context["weekly_plan_summary"]["completed_minutes"], 60)
        self.assertEqual(context["weekly_plan_summary"]["completion_rate"], 50)

        self.assertEqual(context["deliveries"]["total_deliveries"], 2)
        self.assertEqual(len(context["deliveries"]["completed_subjects"]), 1)
        self.assertEqual(len(context["deliveries"]["completed_topics"]), 1)

        self.assertEqual(len(context["study_diary"]), 1)
        diary_session = context["study_diary"][0]["topics"][0]["sessions"][0]
        self.assertEqual(diary_session["id"], prev_session.id)
        self.assertEqual(diary_session["net_minutes"], 75)
        self.assertEqual(
            diary_session["learning_note"], "TaskGroup facilita cancelamento"
        )

        self.assertEqual(context["insight"]["summary"], "Boa constancia na semana.")

        self.assertEqual(
            context["cumulative_until_week"]["total_net_minutes"],
            75 + 45,
        )
        self.assertEqual(context["cumulative_until_week"]["completed_sessions"], 2)
        self.assertEqual(context["cumulative_until_week"]["study_days"], 2)

        self.assertEqual(
            context["cumulative_all_time"]["total_net_minutes"],
            75 + 45 + 60,
        )
        self.assertEqual(context["cumulative_all_time"]["completed_sessions"], 3)
        self.assertEqual(context["cumulative_all_time"]["study_days"], 3)
        self.assertIsNotNone(older_session.id)
        self.assertIsNotNone(future_session.id)

        markdown = build_weekly_review_markdown(context)
        self.assertIn("21/12/2026 - 27/12/2026", markdown)
        self.assertIn("Implementar gather", markdown)
        self.assertIn("TaskGroup facilita cancelamento", markdown)
        self.assertIn("Boa constancia na semana.", markdown)
        self.assertNotIn("Nao deve vazar", markdown)

    def test_get_weekly_review_context_empty_week(self):
        context = get_weekly_review_context(
            self.user,
            week_param="2026-10-05",
            reference_date=self.reference_monday,
        )
        self.assertFalse(context["has_activity"])
        self.assertEqual(context["executive_summary"]["total_net_minutes"], 0)
        self.assertFalse(context["weekly_plan_summary"]["has_plan"])
        self.assertIsNone(context["insight"])
        self.assertIn(
            "Nenhuma sessão concluída nesta semana.", context["markdown_summary"]
        )
