import smtplib

from celery import shared_task

from utils.email import send_email_message


@shared_task(
    bind=True,
    autoretry_for=(OSError, smtplib.SMTPException),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_email_task(self, subject, body, from_email, to_email, html_email=None):
    send_email_message(
        subject=subject,
        body=body,
        to_email=to_email,
        html_email=html_email,
        from_email=from_email,
        log_prefix="[EMAIL]",
    )
