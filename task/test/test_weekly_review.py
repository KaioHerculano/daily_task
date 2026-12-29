import json
from datetime import date, datetime, time
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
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
    WeeklyStudyReview,
)
from task.services import (
    build_weekly_review_ai_prompt,
    build_weekly_review_markdown,
    build_weekly_review_pdf,
    get_available_review_weeks,
    get_weekly_review_context,
    parse_review_week_param,
)
from task.tasks import generate_weekly_review_for_user_task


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
            summary="Insight curto do dashboard nao substitui o resumo.",
        )
        WeeklyStudyReview.objects.create(
            user=self.user,
            week_start=self.prev_week_start,
            week_end=date(2026, 12, 27),
            narrative_summary=(
                "Na semana analisada, os estudos concentraram-se em Asyncio."
            ),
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

        self.assertEqual(context["narrative_source"], "ai")
        self.assertEqual(
            context["narrative_summary"],
            "Na semana analisada, os estudos concentraram-se em Asyncio.",
        )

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
        self.assertIn("os estudos concentraram-se em Asyncio.", markdown)
        self.assertNotIn("Insight curto do dashboard", markdown)
        self.assertNotIn("Nao deve vazar", markdown)

        fallback_context = get_weekly_review_context(
            self.user,
            week_param=self.older_week_start.isoformat(),
            reference_date=self.reference_monday,
        )
        self.assertEqual(fallback_context["narrative_source"], "fallback")
        self.assertIn("Revisar wraps", fallback_context["narrative_summary"])
        self.assertIn("foram registradas", fallback_context["narrative_summary"])

    def test_get_weekly_review_context_empty_week(self):
        context = get_weekly_review_context(
            self.user,
            week_param="2026-10-05",
            reference_date=self.reference_monday,
        )
        self.assertFalse(context["has_activity"])
        self.assertEqual(context["narrative_source"], "empty")
        self.assertEqual(context["narrative_summary"], "")
        self.assertEqual(context["executive_summary"]["total_net_minutes"], 0)
        self.assertFalse(context["weekly_plan_summary"]["has_plan"])
        self.assertIsNone(context["insight"])
        self.assertIn(
            "Nenhuma atividade registrada nesta semana.", context["markdown_summary"]
        )


class WeeklyReviewViewAndNarrativeTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="view_review_user", password="password123"
        )
        self.other_user = User.objects.create_user(
            username="other_view_user", password="password123"
        )
        self.week_start = date(2026, 12, 21)
        self.subject = Subject.objects.create(
            user=self.user,
            name="Django",
            color="#2563EB",
            is_active=False,
            completed_at=_aware_dt(date(2026, 12, 24), 17, 0),
            completion_summary="Views e serviços concluídos.",
        )
        self.topic = Topic.objects.create(
            subject=self.subject,
            name="Class Based Views",
            priority=Topic.Priority.HIGH,
        )
        StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            objective_text="Criar WeeklyReviewView",
            objective_achieved=StudySession.ObjectiveAchieved.YES,
            learning_note="TemplateView simplifica o contexto.",
            next_step="Adicionar exportação em PDF.",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 22), 10, 0),
            end_time=_aware_dt(date(2026, 12, 22), 11, 0),
        )
        other_subject = Subject.objects.create(
            user=self.other_user, name="Segredo", color="#000000"
        )
        other_topic = Topic.objects.create(subject=other_subject, name="Privado")
        StudySession.objects.create(
            user=self.other_user,
            topic=other_topic,
            objective_text="Sessão confidencial",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 22), 10, 0),
            end_time=_aware_dt(date(2026, 12, 22), 11, 0),
        )

    def test_weekly_review_view_requires_login(self):
        response = self.client.get(reverse("weekly_review"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_weekly_review_view_renders_and_isolates_user(self):
        self.client.force_login(self.user)
        response = self.client.get(
            f"{reverse('weekly_review')}?week={self.week_start.isoformat()}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "21/12/2026 - 27/12/2026")
        self.assertContains(response, "Resumo da Semana")
        self.assertContains(response, "Criar WeeklyReviewView")
        self.assertContains(response, "Views e serviços concluídos.")
        self.assertNotContains(response, "Sessão confidencial")

    def test_build_weekly_review_ai_prompt_contains_deliveries_and_impersonal_pt_br(
        self,
    ):
        context = get_weekly_review_context(
            self.user, week_param=self.week_start.isoformat()
        )
        prompt = build_weekly_review_ai_prompt(self.user, context)
        parsed = json.loads(prompt)
        self.assertEqual(parsed["language"], "pt-BR")
        self.assertEqual(parsed["tone"], "impersonal")
        self.assertEqual(
            parsed["deliveries"]["completed_subjects"][0]["name"], "Django"
        )
        self.assertEqual(
            parsed["study_diary"][0]["topics"][0]["sessions"][0]["learning_note"],
            "TemplateView simplifica o contexto.",
        )

    @patch("task.views.weekly_review.generate_weekly_review_for_user_task.delay")
    def test_generate_summary_view_enqueues_celery_task_and_enforces_rate_limit(
        self, mock_delay
    ):
        self.client.force_login(self.user)
        url = reverse("generate_weekly_review_summary")

        first_res = self.client.post(
            url, {"week": self.week_start.isoformat()}, follow=True
        )
        self.assertEqual(first_res.status_code, 200)
        self.assertContains(first_res, "Resumo semanal em processamento pela IA.")
        mock_delay.assert_called_once_with(self.user.id, self.week_start.isoformat())

        second_res = self.client.post(
            url, {"week": self.week_start.isoformat()}, follow=True
        )
        self.assertContains(second_res, "Aguarde 60 segundos")
        self.assertEqual(mock_delay.call_count, 1)

    @patch(
        "task.views.weekly_review.generate_weekly_review_for_user_task.delay",
        side_effect=RuntimeError("redis connection password leaked"),
    )
    def test_generate_summary_view_hides_internal_broker_error(self, _mock_delay):
        self.client.force_login(self.user)
        res = self.client.post(
            reverse("generate_weekly_review_summary"),
            {"week": self.week_start.isoformat()},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertContains(
            res, "Não foi possível enfileirar a geração do resumo no momento."
        )
        self.assertNotContains(res, "redis connection password leaked")

    @override_settings(
        AI_PROVIDER="openrouter",
        AI_MODEL="test-model",
        AI_APP_NAME="test-app",
        AI_SITE_URL="http://testserver",
        AI_REQUEST_TIMEOUT=30,
        OPENROUTER_API_KEY="test-key",
        OPENROUTER_API_URL="http://provider.test",
    )
    @patch("task.ai.providers.request.urlopen")
    def test_generate_weekly_review_task_saves_review_separately(self, mock_urlopen):
        response = MagicMock()
        response.read.return_value = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "narrative_summary": (
                                        "Na semana analisada, houve dedicação "
                                        "ao estudo de Django com foco em "
                                        "Class Based Views.\n\n"
                                        "Os aprendizados consolidaram o uso de "
                                        "TemplateView, mantendo o próximo passo "
                                        "direcionado para a exportação em PDF."
                                    )
                                }
                            )
                        }
                    }
                ]
            }
        ).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = response

        review_id = generate_weekly_review_for_user_task(
            self.user.id, self.week_start.isoformat()
        )
        self.assertIsNotNone(review_id)
        review = WeeklyStudyReview.objects.get(id=review_id)
        self.assertIn("houve dedicação ao estudo de Django", review.narrative_summary)
        self.assertEqual(StudyInsight.objects.filter(user=self.user).count(), 0)

    def test_build_weekly_review_pdf_handles_special_xml_chars_and_accents(self):
        StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            objective_text="Validar <escape> & acentuação",
            learning_note="Comparação x < y & a > b em produção.",
            status=StudySession.Status.COMPLETED,
            start_time=_aware_dt(date(2026, 12, 23), 10, 0),
            end_time=_aware_dt(date(2026, 12, 23), 10, 30),
        )
        context = get_weekly_review_context(
            self.user, week_param=self.week_start.isoformat()
        )
        pdf_bytes = build_weekly_review_pdf(context, username=self.user.username)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_weekly_review_pdf_view_requires_login_and_returns_pdf(self):
        url = f"{reverse('weekly_review_pdf')}?week={self.week_start.isoformat()}"
        anon_res = self.client.get(url)
        self.assertEqual(anon_res.status_code, 302)

        self.client.force_login(self.user)
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/pdf")
        self.assertIn(
            'attachment; filename="resumo-semanal-2026-12-21.pdf"',
            res["Content-Disposition"],
        )
        self.assertTrue(res.content.startswith(b"%PDF-"))

    def test_get_weekly_review_context_query_count_is_stable(self):
        with CaptureQueriesContext(connection) as baseline:
            get_weekly_review_context(self.user, week_param=self.week_start.isoformat())

        for idx in range(5):
            StudySession.objects.create(
                user=self.user,
                topic=self.topic,
                objective_text=f"Sessão extra {idx}",
                status=StudySession.Status.COMPLETED,
                start_time=_aware_dt(date(2026, 12, 24), 9 + idx, 0),
                end_time=_aware_dt(date(2026, 12, 24), 9 + idx, 30),
            )

        with CaptureQueriesContext(connection) as scaled:
            get_weekly_review_context(self.user, week_param=self.week_start.isoformat())

        self.assertEqual(len(scaled), len(baseline))
