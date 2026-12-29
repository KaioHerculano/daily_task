from datetime import timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.utils import timezone
from faker import Faker

from accounts.models import UserProfile
from task.models import DailyReminderLog, Subject, TaskDay, Topic, WeeklyPlan
from task.services import get_streak_data, get_weekly_goal_data
from task.tasks import (
    generate_weekly_plan_for_user_task,
    generate_weekly_plans,
    process_user_reminder,
    send_daily_reminders,
    send_weekly_plan_email,
)

fake = Faker()


class DailyReminderTaskTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username=fake.user_name(), email=fake.email(), password=fake.password()
        )
        self.profile, _ = UserProfile.objects.get_or_create(user=self.user)
        self.today = timezone.localdate()

    def test_streak_calculation(self):
        TaskDay.objects.create(user=self.user, date=self.today)
        TaskDay.objects.create(user=self.user, date=self.today - timedelta(days=1))
        TaskDay.objects.create(user=self.user, date=self.today - timedelta(days=2))
        TaskDay.objects.create(user=self.user, date=self.today - timedelta(days=4))
        TaskDay.objects.create(user=self.user, date=self.today - timedelta(days=5))
        data = get_streak_data(self.user)
        self.assertEqual(data["current_streak"], 3)
        self.assertEqual(data["best_streak"], 3)

    def test_weekly_goal_calculation(self):
        self.user.profile.weekly_goal = 4
        self.user.profile.save()
        start_of_week = self.today - timedelta(days=self.today.weekday())
        TaskDay.objects.create(user=self.user, date=start_of_week)
        TaskDay.objects.create(user=self.user, date=start_of_week + timedelta(days=1))
        data = get_weekly_goal_data(self.user)
        self.assertEqual(data["weekly_goal"], 4)
        self.assertEqual(data["days_studied_this_week"], 2)
        self.assertEqual(data["goal_percentage"], 50)

    @patch("task.tasks.process_user_reminder.delay")
    def test_send_daily_reminders_prevents_duplicates(self, mock_process_reminder):
        user2 = User.objects.create_user(username=fake.user_name(), email=fake.email())
        TaskDay.objects.create(user=user2, date=self.today)
        processed_count = send_daily_reminders()
        self.assertEqual(processed_count, 1)
        self.assertEqual(mock_process_reminder.call_count, 1)
        DailyReminderLog.objects.create(user=self.user, date=self.today)
        mock_process_reminder.reset_mock()
        processed_count_2 = send_daily_reminders()
        self.assertEqual(processed_count_2, 0)
        self.assertEqual(mock_process_reminder.call_count, 0)

    def test_process_user_reminder_skips_when_taskday_exists_in_user_timezone(self):
        self.user.profile.timezone = "Asia/Tokyo"
        self.user.profile.save()
        tokyo_today = timezone.localdate(timezone=ZoneInfo("Asia/Tokyo"))
        TaskDay.objects.create(user=self.user, date=tokyo_today)

        process_user_reminder(self.user.id)

        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(
            DailyReminderLog.objects.filter(user=self.user, date=tokyo_today).exists()
        )


class WeeklyPlanTaskTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username=fake.user_name(), email=fake.email(), password=fake.password()
        )
        self.subject = Subject.objects.create(user=self.user, name="Software")
        self.topic = Topic.objects.create(subject=self.subject, name="Architecture")

    @patch("task.tasks.generate_weekly_plan_for_user_task.delay")
    def test_generate_weekly_plans_enqueues_active_users(self, mock_enqueue):
        User.objects.create_user(
            username=fake.user_name(), email=fake.email(), password=fake.password()
        )

        count = generate_weekly_plans()

        self.assertEqual(count, 1)
        mock_enqueue.assert_called_once_with(self.user.id, None)

    @patch("task.tasks.send_weekly_plan_email.delay")
    @patch("task.tasks.generate_weekly_plan_with_status")
    def test_generate_weekly_plan_for_user_task_sends_email_only_when_created(
        self, mock_generate, mock_send_email
    ):
        plan = WeeklyPlan.objects.create(
            user=self.user,
            week_start=timezone.localdate(),
            week_end=timezone.localdate() + timedelta(days=6),
        )
        mock_generate.return_value = (plan, True)

        result_created = generate_weekly_plan_for_user_task(self.user.id)

        self.assertTrue(result_created)
        mock_send_email.assert_called_once_with(
            self.user.id, plan_id=plan.id, status="success"
        )

        mock_send_email.reset_mock()
        mock_generate.return_value = (plan, False)

        result_existing = generate_weekly_plan_for_user_task(self.user.id)

        self.assertFalse(result_existing)
        mock_send_email.assert_not_called()

    @patch("task.tasks.send_weekly_plan_email.delay")
    @patch("task.tasks.generate_weekly_plan_with_status")
    def test_generate_weekly_plan_for_user_task_sends_failure_email_on_error(
        self, mock_generate, mock_send_email
    ):
        mock_generate.side_effect = RuntimeError("AI failure")

        result = generate_weekly_plan_for_user_task(self.user.id)

        self.assertFalse(result)
        mock_send_email.assert_called_once_with(
            self.user.id, plan_id=None, status="failure"
        )

    def test_send_weekly_plan_email_success(self):
        today = timezone.localdate()
        plan = WeeklyPlan.objects.create(
            user=self.user,
            week_start=today,
            week_end=today + timedelta(days=6),
        )
        send_weekly_plan_email(self.user.id, plan_id=plan.id, status="success")
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, [self.user.email])
        self.assertEqual(email.subject, "Seu plano de estudos semanal está pronto!")
        self.assertIn(
            "Seu plano estratégico de estudos para esta semana foi gerado", email.body
        )
        self.assertEqual(len(email.alternatives), 1)
        self.assertIn("Acessar Meu Plano Semanal", email.alternatives[0][0])

    def test_send_weekly_plan_email_failure(self):
        send_weekly_plan_email(self.user.id, plan_id=None, status="failure")
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, [self.user.email])
        self.assertEqual(
            email.subject, "Aviso: Não foi possível gerar seu plano semanal de estudos"
        )
        self.assertIn("Não foi possível gerar automaticamente", email.body)
        self.assertEqual(len(email.alternatives), 1)
        self.assertIn("Acessar Daily Task", email.alternatives[0][0])

    def test_send_weekly_plan_email_nonexistent_user(self):
        send_weekly_plan_email(999999, plan_id=None, status="success")
        self.assertEqual(len(mail.outbox), 0)

    def test_send_weekly_plan_email_user_without_email(self):
        user_no_email = User.objects.create_user(
            username=fake.user_name(), email="", password=fake.password()
        )
        send_weekly_plan_email(user_no_email.id, plan_id=None, status="success")
        self.assertEqual(len(mail.outbox), 0)

    @patch("django.core.mail.EmailMultiAlternatives.send")
    def test_send_weekly_plan_email_raises_on_mail_error(self, mock_send):
        mock_send.side_effect = RuntimeError("SMTP connection failed")
        with self.assertRaises(RuntimeError):
            send_weekly_plan_email(self.user.id, plan_id=None, status="success")
