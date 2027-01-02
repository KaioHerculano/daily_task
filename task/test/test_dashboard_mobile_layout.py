from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from task.models import Subject, Topic, WeeklyPlan, WeeklyPlanItem
from task.services.css_audit import find_undefined_utility_classes


class DashboardCSSContractTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="css_contract_user", password="password123"
        )
        self.subject = Subject.objects.create(user=self.user, name="Django")
        self.topic = Topic.objects.create(
            subject=self.subject,
            name="Templates e CSS Responsivo",
            priority=Topic.Priority.HIGH,
        )
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        self.plan = WeeklyPlan.objects.create(
            user=self.user,
            week_start=week_start,
            week_end=week_end,
        )
        WeeklyPlanItem.objects.create(
            plan=self.plan,
            day_of_week=today.weekday(),
            topic=self.topic,
            duration_minutes=60,
        )
        self.client.force_login(self.user)

    def test_find_undefined_utility_classes_detects_missing_and_escaped_selectors(self):
        html = (
            '<div class="tw-flex tw-overflow-x-auto tw-gap-1.5 '
            'sm:tw-items-center hover:tw-bg-slate-100"></div>'
        )
        css = (
            ".tw-flex { display: flex; }\n"
            ".tw-gap-1\\.5 { gap: 0.375rem; }\n"
            ".hover\\:tw-bg-slate-100:hover { background-color: #f1f5f9; }\n"
        )
        missing = find_undefined_utility_classes(html, css)
        self.assertEqual(missing, {"tw-overflow-x-auto", "sm:tw-items-center"})

    def test_dashboard_html_has_zero_undefined_tw_classes_against_dashboard_css(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("task/css/dashboard.css", html)

        css_path = Path(settings.BASE_DIR) / "task/static/task/css/dashboard.css"
        self.assertTrue(css_path.exists())
        css = css_path.read_text(encoding="utf-8")

        missing = find_undefined_utility_classes(html, css)
        self.assertEqual(missing, set())

    def test_base_template_contains_horizontal_overflow_clip(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("overflow-x: clip;", html)
        self.assertIn("max-width: 100%;", html)

    def test_dashboard_css_prevents_mobile_horizontal_bleed(self):
        css_path = Path(settings.BASE_DIR) / "task/static/task/css/dashboard.css"
        css = css_path.read_text(encoding="utf-8")
        self.assertIn("overflow-x: clip;", css)
        self.assertIn("@media (max-width: 767.98px)", css)
        self.assertIn("margin-left: 0;", css)
        self.assertIn("margin-right: 0;", css)

    def test_weekly_plan_card_uses_partial_and_mobile_scrollable_day_strip(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "components/_weekly_plan_card.html")

        html = response.content.decode("utf-8")
        self.assertIn("weekly-day-tabs", html)
        self.assertIn("weekly-day-tab", html)
        self.assertIn('data-day="', html)
        self.assertIn("weekly-day-header", html)
        self.assertIn("weekly-plan-progress-bar", html)
        self.assertIn("scrollSelectedDayIntoView", html)

    def test_dashboard_css_defines_mobile_weekly_plan_strip_rules(self):
        css_path = Path(settings.BASE_DIR) / "task/static/task/css/dashboard.css"
        css = css_path.read_text(encoding="utf-8")
        self.assertIn(".weekly-day-tabs", css)
        self.assertIn("scroll-snap-type: x proximity;", css)
        self.assertIn("white-space: nowrap;", css)
        self.assertIn("scroll-snap-align: center;", css)
        self.assertIn(".weekly-day-header", css)


