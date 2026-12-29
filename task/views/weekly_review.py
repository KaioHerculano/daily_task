import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.shortcuts import redirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from task.ai.providers import AIProviderError
from task.services import (
    generate_weekly_review_narrative,
    get_weekly_review_context,
    parse_review_week_param,
)

logger = logging.getLogger(__name__)


class WeeklyReviewView(LoginRequiredMixin, TemplateView):
    template_name = "weekly_review.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        week_param = self.request.GET.get("week")
        context.update(
            get_weekly_review_context(self.request.user, week_param=week_param)
        )
        return context


class WeeklyReviewGenerateSummaryView(LoginRequiredMixin, View):
    def post(self, request):
        week_start = parse_review_week_param(request.POST.get("week"))
        redirect_url = f"{reverse('weekly_review')}?week={week_start.isoformat()}"
        cache_key = f"rate_limit_weekly_review_{request.user.id}"

        if not cache.add(cache_key, True, timeout=60):
            messages.warning(
                request,
                "Aguarde 60 segundos antes de gerar um novo resumo semanal.",
            )
            return redirect(redirect_url)

        review_context = get_weekly_review_context(
            request.user, week_param=week_start.isoformat()
        )
        has_sessions = review_context["executive_summary"]["completed_sessions"] > 0
        has_deliveries = review_context["deliveries"]["total_deliveries"] > 0
        if not has_sessions and not has_deliveries:
            messages.warning(
                request,
                "Registre ao menos uma sessão ou entrega concluída na semana "
                "para gerar o resumo.",
            )
            return redirect(redirect_url)

        try:
            generate_weekly_review_narrative(request.user, week_start=week_start)
            messages.success(request, "Resumo semanal gerado com sucesso!")
        except AIProviderError:
            logger.exception("AI provider failed while generating weekly review")
            messages.error(
                request,
                "Não foi possível gerar o resumo com IA no momento. "
                "Tente novamente em instantes.",
            )
        except Exception:
            logger.exception("Unexpected error while generating weekly review")
            messages.error(
                request,
                "Ocorreu um erro inesperado ao gerar o resumo semanal.",
            )

        return redirect(redirect_url)
