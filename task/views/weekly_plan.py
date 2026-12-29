import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views import View

from task.exceptions import InvalidPlanItemError
from task.services import generate_weekly_plan_with_ai, toggle_plan_item_status

logger = logging.getLogger(__name__)


def _wants_json(request) -> bool:
    return request.headers.get(
        "x-requested-with"
    ) == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", "")


class WeeklyPlanGenerateView(LoginRequiredMixin, View):
    def post(self, request):
        cache_key = f"rate_limit_weekly_plan_{request.user.id}"
        wants_json = _wants_json(request)

        if not cache.add(cache_key, True, timeout=60):
            if wants_json:
                return JsonResponse(
                    {
                        "status": "error",
                        "message": (
                            "Aguarde 60 segundos antes de solicitar "
                            "uma nova geração de plano."
                        ),
                    },
                    status=429,
                )
            messages.warning(
                request,
                "Aguarde 60 segundos antes de solicitar uma nova geração de plano.",
            )
            return redirect("dashboard")

        plan = generate_weekly_plan_with_ai(request.user, force_refresh=True)

        if not plan:
            if wants_json:
                return JsonResponse(
                    {
                        "status": "error",
                        "message": (
                            "Nenhum tópico pendente encontrado para "
                            "gerar o plano semanal."
                        ),
                    },
                    status=400,
                )
            messages.warning(
                request,
                "Cadastre matérias e tópicos pendentes para gerar o plano semanal.",
            )
            return redirect("dashboard")

        if wants_json:
            return JsonResponse(
                {
                    "status": "success",
                    "message": "Plano semanal gerado com sucesso!",
                    "plan_id": plan.id,
                }
            )

        messages.success(request, "Plano semanal gerado com sucesso!")
        return redirect("dashboard")


class WeeklyPlanItemToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        try:
            item = toggle_plan_item_status(request.user, pk)
            return JsonResponse(
                {
                    "status": "success",
                    "item_id": item.id,
                    "is_completed": item.is_completed,
                    "completed_at": (
                        item.completed_at.isoformat() if item.completed_at else None
                    ),
                    "day_of_week": item.day_of_week,
                    "duration_minutes": item.duration_minutes,
                }
            )
        except InvalidPlanItemError as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=404)
        except Exception:
            logger.exception("Unexpected error toggling weekly plan item")
            return JsonResponse(
                {"status": "error", "message": "Erro interno do servidor."},
                status=500,
            )
