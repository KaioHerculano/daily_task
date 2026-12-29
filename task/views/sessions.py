import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView

from task.exceptions import TimerPersistenceError
from task.services import (
    delete_active_session,
    get_active_study_session,
    pause_session,
    resume_session,
    start_session,
    stop_session,
)

logger = logging.getLogger(__name__)


class StartSessionView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            topic_id = request.POST.get("topic_id")
            objective_text = request.POST.get("objective_text", "")
            if not topic_id:
                return JsonResponse({"error": "topic_id is required"}, status=400)
            session = start_session(request.user, topic_id, objective_text)
            return JsonResponse({"status": "started", "session_id": session.id})
        except TimerPersistenceError as e:
            return JsonResponse(
                {"error": str(e), "code": e.__class__.__name__}, status=400
            )
        except Exception:
            logger.exception("Unexpected error in session view")
            return JsonResponse({"error": "Erro interno do servidor."}, status=500)


class PauseSessionView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            session = pause_session(request.user)
            return JsonResponse({"status": "paused", "session_id": session.id})
        except TimerPersistenceError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except Exception:
            logger.exception("Unexpected error in session view")
            return JsonResponse({"error": "Erro interno do servidor."}, status=500)


class ResumeSessionView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            session = resume_session(request.user)
            return JsonResponse({"status": "resumed", "session_id": session.id})
        except TimerPersistenceError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except Exception:
            logger.exception("Unexpected error in session view")
            return JsonResponse({"error": "Erro interno do servidor."}, status=500)


class StopSessionView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            session = stop_session(
                request.user,
                objective_achieved=request.POST.get("objective_achieved", "PENDING"),
                objective_result=request.POST.get("objective_result", ""),
                learning_note=request.POST.get("learning_note", ""),
                next_step=request.POST.get("next_step", ""),
            )
            return JsonResponse({"status": "stopped", "session_id": session.id})
        except TimerPersistenceError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except Exception:
            logger.exception("Unexpected error in session view")
            return JsonResponse({"error": "Erro interno do servidor."}, status=500)


class CancelSessionView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            delete_active_session(request.user)
            return JsonResponse({"status": "cancelled"})
        except TimerPersistenceError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except Exception:
            logger.exception("Unexpected error in session view")
            return JsonResponse({"error": "Erro interno do servidor."}, status=500)


class TimerWidgetView(LoginRequiredMixin, TemplateView):
    template_name = "components/_timer_widget.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        session = get_active_study_session(self.request.user)
        context["active_session"] = session
        if session:
            context["elapsed_seconds"] = int(session.net_time.total_seconds())
        else:
            context["elapsed_seconds"] = 0
        return context
