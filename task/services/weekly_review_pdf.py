from django.template.loader import render_to_string
from weasyprint import HTML


def build_weekly_review_pdf(review_context: dict, username: str = "") -> bytes:
    html = render_to_string(
        "weekly_review/report_pdf.html",
        {**review_context, "username": username},
    )
    return HTML(string=html).write_pdf()
