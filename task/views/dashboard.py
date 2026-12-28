from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import TemplateView

from task.forms import SubjectForm, TaskDayForm, TopicForm
from task.services import (
    get_completed_studies_context,
    get_study_dashboard_context,
)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update(
            get_study_dashboard_context(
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


class CompletedStudiesView(LoginRequiredMixin, TemplateView):
    template_name = "completed_studies.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_completed_studies_context(self.request.user))
        return context
