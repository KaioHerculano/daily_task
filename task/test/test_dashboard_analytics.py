from datetime import timedelta

from django.contrib.auth.models import User
from django.db import connection
from django.test import RequestFactory, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from faker import Faker

from task.models import SessionPause, StudySession, Subject, Topic
from task.services import (
    get_calendar_data,
    get_delayed_topics,
    get_monthly_chart_data,
    get_weekly_net_time,
)

fake = Faker()


class DashboardAnalyticsTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username=fake.user_name(), email=fake.email(), password=fake.password()
        )
        self.subject = Subject.objects.create(user=self.user, name="Math")
        self.topic = Topic.objects.create(subject=self.subject, name="Algebra")
        self.client.force_login(self.user)

    def test_weekly_net_time_subtracts_pauses(self):
        start_time = timezone.now().replace(hour=12, minute=0, second=0)
        session = StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            objective_text="Study equations",
            objective_result="Finished examples.",
            learning_note="Factoring needs practice.",
            start_time=start_time,
            end_time=start_time + timedelta(hours=2),
            status=StudySession.Status.COMPLETED,
        )
        SessionPause.objects.create(
            session=session,
            pause_start=start_time + timedelta(minutes=30),
            pause_end=start_time + timedelta(minutes=45),
        )

        data = get_weekly_net_time(self.user)

        self.assertEqual(data["weekly_net_time_values"][-1], 1.75)

    def test_delayed_topics_returns_topics_without_recent_session(self):
        delayed_topic = Topic.objects.create(subject=self.subject, name="Geometry")
        start_time = timezone.now() - timedelta(days=1)
        StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            objective_text="Study equations",
            objective_result="Done.",
            learning_note="Clear.",
            start_time=start_time,
            end_time=start_time + timedelta(hours=1),
            status=StudySession.Status.COMPLETED,
        )

        topics = list(get_delayed_topics(self.user))

        self.assertIn(delayed_topic, topics)
        self.assertNotIn(self.topic, topics)

    def test_dashboard_query_count_is_stable(self):
        for index in range(3):
            Topic.objects.create(subject=self.subject, name=f"Topic {index}")

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(queries), 18)

    def test_calendar_data_handles_invalid_query_params(self):
        factory = RequestFactory()
        today = timezone.localdate()
        request = factory.get("/?month=abc&year=99999")
        data = get_calendar_data(self.user, request)
        self.assertEqual(data["selected_month"], today.month)
        self.assertEqual(data["selected_year"], today.year)

        request_out_of_range = factory.get("/?month=13&year=2025")
        data_out_of_range = get_calendar_data(self.user, request_out_of_range)
        self.assertEqual(data_out_of_range["selected_month"], today.month)
        self.assertEqual(data_out_of_range["selected_year"], 2025)

    def test_monthly_chart_data_caps_year_range_and_handles_invalid_params(self):
        factory = RequestFactory()
        today = timezone.localdate()

        request_dos = factory.get("/?start_year=1&end_year=9999")
        data_dos = get_monthly_chart_data(self.user, request_dos)
        self.assertLessEqual(len(data_dos["monthly_labels"]), 132)
        self.assertEqual(data_dos["end_year"] - data_dos["start_year"], 10)

        request_invalid = factory.get("/?start_year=abc&end_year=xyz")
        data_invalid = get_monthly_chart_data(self.user, request_invalid)
        self.assertEqual(data_invalid["start_year"], today.year)
        self.assertEqual(data_invalid["end_year"], today.year)
