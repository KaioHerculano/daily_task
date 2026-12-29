from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic.edit import CreateView

from task.exceptions import TimerPersistenceError
from task.forms import SubjectForm, TopicForm
from task.models import Subject, Topic
from task.services import (
    complete_subject,
    complete_topic,
    delete_subject,
    delete_topic,
    update_topic,
)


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
