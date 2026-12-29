from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.forms import AsyncPasswordResetForm
from accounts.models import UserProfile


class AuthFlowTest(TestCase):
    def test_register_view_get_anonymous(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)

    def test_register_view_get_authenticated_redirects_to_dashboard(self):
        user = User.objects.create_user(
            username="existing_user",
            email="existing@example.com",
            password="StrongPassword123!",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("register"))
        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )

    def test_register_view_post_valid_creates_user_profile_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_student",
                "email": "student@example.com",
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertRedirects(
            response, reverse("dashboard"), fetch_redirect_response=False
        )
        user = User.objects.get(username="new_student")
        self.assertEqual(user.email, "student@example.com")
        self.assertTrue(UserProfile.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    def test_register_view_post_invalid_does_not_create_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "bad_student",
                "email": "bad@example.com",
                "password1": "StrongPassword123!",
                "password2": "DifferentPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="bad_student").exists())

    def test_login_view_post_valid_and_invalid(self):
        user = User.objects.create_user(
            username="login_user",
            email="login@example.com",
            password="StrongPassword123!",
        )

        invalid_response = self.client.post(
            reverse("login"),
            {"username": "login_user", "password": "WrongPassword!"},
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        valid_response = self.client.post(
            reverse("login"),
            {"username": "login_user", "password": "StrongPassword123!"},
        )
        self.assertRedirects(
            valid_response, reverse("dashboard"), fetch_redirect_response=False
        )
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    @patch("accounts.forms.send_email_task.delay")
    def test_async_password_reset_form_enqueues_send_email_task(self, mock_delay):
        user = User.objects.create_user(
            username="reset_user",
            email="reset@example.com",
            password="StrongPassword123!",
        )
        form = AsyncPasswordResetForm()
        context = {
            "email": user.email,
            "domain": "testserver",
            "site_name": "Daily Task",
            "uid": "MQ",
            "user": user,
            "token": "abc-token",
            "protocol": "http",
        }

        form.send_mail(
            subject_template_name="registration/password_reset_subject.txt",
            email_template_name="registration/password_reset_email.html",
            context=context,
            from_email="noreply@example.com",
            to_email=user.email,
            html_email_template_name="registration/password_reset_email_html.html",
        )

        mock_delay.assert_called_once()
        args = mock_delay.call_args.args
        self.assertEqual(args[2], "noreply@example.com")
        self.assertEqual(args[3], "reset@example.com")
        self.assertIn("abc-token", args[1])
        self.assertIn("abc-token", args[4])
