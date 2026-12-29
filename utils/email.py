import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from utils.security import mask_email

logger = logging.getLogger(__name__)


def send_email_message(
    subject,
    body,
    to_email,
    html_email=None,
    from_email=None,
    log_prefix="[EMAIL]",
):
    resolved_from_email = from_email or settings.DEFAULT_FROM_EMAIL
    masked_to_email = mask_email(to_email)
    try:
        email_message = EmailMultiAlternatives(
            subject, body, resolved_from_email, [to_email]
        )
        if html_email:
            email_message.attach_alternative(html_email, "text/html")
        email_message.send()
        logger.info(f"{log_prefix} Sucesso ao enviar para {masked_to_email}")
    except Exception as exc:
        logger.error(f"{log_prefix} Erro ao enviar para {masked_to_email}: {exc}")
        raise
