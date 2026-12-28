import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import TemplateView
from django.views.generic.edit import CreateView

from . import services
from .ai_services import generate_weekly_plan_with_ai
from .exceptions import InvalidPlanItemError, TimerPersistenceError
from .forms import SubjectForm, TaskDayForm, TopicForm
from .models import Subject, Topic
from .services import (
    complete_subject,
    complete_topic,
    delete_active_session,
    delete_subject,
    delete_topic,
    pause_session,
    resume_session,
    start_session,
    stop_session,
    update_topic,
)

logger = logging.getLogger(__name__)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update(
            services.get_study_dashboard_context(
                user,
                month=self.request.GET.get("month"),
                year=self.request.GET.get("year"),
                start_year=self.request.GET.get("start_year"),
                end_year=self.request.GET.get("end_year"),
            )
        )
        context["form"] = TaskDayForm()
        context["subject_form"] = SubjectForm()
        context["topic_form"] = TopicForm(user=user)
        return context

    def post(self, request, *args, **kwargs):
        form = TaskDayForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Dia marcado com sucesso!")
        else:
            for error in form.errors.values():
                messages.error(request, error)
        return redirect("dashboard")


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

        session = services.get_active_study_session(self.request.user)
        context["active_session"] = session
        if session:
            context["elapsed_seconds"] = int(session.net_time.total_seconds())
        else:
            context["elapsed_seconds"] = 0
        return context


class CompletedStudiesView(LoginRequiredMixin, TemplateView):
    template_name = "completed_studies.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(services.get_completed_studies_context(self.request.user))
        return context


class SubjectCreateView(LoginRequiredMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = "home.html"
    success_url = reverse_lazy("dashboard")

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Matéria criada com sucesso!")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Erro ao criar matéria. Verifique os dados.")
        return redirect("dashboard")


class TopicCreateView(LoginRequiredMixin, CreateView):
    model = Topic
    form_class = TopicForm
    template_name = "home.html"
    success_url = reverse_lazy("dashboard")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        if form.instance.subject.user != self.request.user:
            messages.error(self.request, "Matéria inválida.")
            return redirect("dashboard")
        messages.success(self.request, "Tópico criado com sucesso!")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Erro ao criar tópico. Verifique os dados.")
        return redirect("dashboard")


class SubjectDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        try:
            _, result = delete_subject(request.user, pk)
            if result == "deactivated":
                messages.success(request, "Matéria desativada e histórico preservado.")
            else:
                messages.success(request, "Matéria removida com sucesso.")
        except TimerPersistenceError as e:
            messages.error(request, str(e))
        return redirect("dashboard")


class TopicDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        try:
            _, result = delete_topic(request.user, pk)
            if result == "deactivated":
                messages.success(request, "Tópico desativado e histórico preservado.")
            else:
                messages.success(request, "Tópico removido com sucesso.")
        except TimerPersistenceError as e:
            messages.error(request, str(e))
        return redirect("dashboard")


class SubjectCompleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        try:
            complete_subject(
                request.user,
                pk,
                request.POST.get("completion_summary", ""),
            )
            messages.success(request, "Matéria finalizada com sucesso.")
        except TimerPersistenceError as e:
            messages.error(request, str(e))
        return redirect("dashboard")


class TopicCompleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        try:
            complete_topic(
                request.user,
                pk,
                request.POST.get("completion_summary", ""),
            )
            messages.success(request, "Tópico finalizado com sucesso.")
        except TimerPersistenceError as e:
            messages.error(request, str(e))
        return redirect("dashboard")


class TopicUpdateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        name = request.POST.get("name", "")
        priority = request.POST.get("priority", "")
        try:
            update_topic(request.user, pk, name, priority)
            messages.success(request, "Tópico atualizado com sucesso!")
        except TimerPersistenceError as e:
            messages.error(request, str(e))
        return redirect("dashboard")


class WeeklyPlanGenerateView(LoginRequiredMixin, View):

    def post(self, request):
        cache_key = f"rate_limit_weekly_plan_{request.user.id}"
        if not cache.add(cache_key, True, timeout=60):
            if request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
                return JsonResponse(
                    {
                        "status": "error",
                        "message": "Aguarde 60 segundos antes de solicitar uma nova geração de plano.",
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
            if request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
                return JsonResponse(
                    {
                        "status": "error",
                        "message": "Nenhum tópico pendente encontrado para gerar o plano semanal.",
                    },
                    status=400,
                )
            messages.warning(
                request,
                "Cadastre matérias e tópicos pendentes para gerar o plano semanal.",
            )
            return redirect("dashboard")

        if request.headers.get("x-requested-with") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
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
            item = services.toggle_plan_item_status(request.user, pk)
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


