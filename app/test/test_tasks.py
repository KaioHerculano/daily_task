from unittest.mock import patch

from django.core import mail
from django.test import SimpleTestCase, override_settings

from app.tasks import send_email_task


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class SendEmailTaskTest(SimpleTestCase):
    def test_send_email_task_sends_plain_and_html_email(self):
        send_email_task(
            "Subject",
            "Body",
            "from@example.com",
            "user@example.com",
            "<p>Body</p>",
        )

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.subject, "Subject")
        self.assertEqual(message.body, "Body")
        self.assertEqual(message.from_email, "from@example.com")
        self.assertEqual(message.to, ["user@example.com"])
        self.assertEqual(message.alternatives, [("<p>Body</p>", "text/html")])

    @patch("utils.email.EmailMultiAlternatives.send")
    def test_send_email_task_propagates_error(self, mock_send):
        mock_send.side_effect = OSError("network error")

        with self.assertRaises(OSError):
            send_email_task(
                "Subject",
                "Body",
                "from@example.com",
                "user@example.com",
            )
