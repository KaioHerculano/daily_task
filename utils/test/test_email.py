from unittest.mock import patch

from django.core import mail
from django.test import SimpleTestCase, override_settings

from utils.email import send_email_message


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="Daily Task <noreply@example.com>",
)
class SendEmailMessageTest(SimpleTestCase):
    def test_send_email_message_plain_text_and_logs_masked_email(self):
        with self.assertLogs("utils.email", level="INFO") as cm:
            send_email_message(
                subject="Subject",
                body="Plain body",
                to_email="student@example.com",
            )

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.subject, "Subject")
        self.assertEqual(message.body, "Plain body")
        self.assertEqual(message.from_email, "Daily Task <noreply@example.com>")
        self.assertEqual(message.to, ["student@example.com"])
        self.assertEqual(message.alternatives, [])
        self.assertIn("st***t@ex***.com", cm.output[0])
        self.assertNotIn("student@example.com", cm.output[0])

    def test_send_email_message_with_html_alternative(self):
        send_email_message(
            subject="HTML Subject",
            body="Plain body",
            to_email="student@example.com",
            html_email="<p>HTML body</p>",
            from_email="custom@example.com",
        )

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.from_email, "custom@example.com")
        self.assertEqual(message.alternatives, [("<p>HTML body</p>", "text/html")])

    @patch("utils.email.EmailMultiAlternatives.send")
    def test_send_email_message_logs_and_reraises_on_failure(self, mock_send):
        mock_send.side_effect = OSError("smtp down")

        with self.assertLogs("utils.email", level="ERROR") as cm:
            with self.assertRaises(OSError):
                send_email_message(
                    subject="Subject",
                    body="Plain body",
                    to_email="student@example.com",
                )

        self.assertIn("st***t@ex***.com", cm.output[0])
        self.assertNotIn("student@example.com", cm.output[0])
