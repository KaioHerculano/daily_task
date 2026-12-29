from django.urls import path

from . import views

urlpatterns = [
    path("", views.LandingView.as_view(), name="landing"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path(
        "completed-studies/",
        views.CompletedStudiesView.as_view(),
        name="completed_studies",
    ),
    path("session/start/", views.StartSessionView.as_view(), name="start_session"),
    path("session/pause/", views.PauseSessionView.as_view(), name="pause_session"),
    path("session/resume/", views.ResumeSessionView.as_view(), name="resume_session"),
    path("session/stop/", views.StopSessionView.as_view(), name="stop_session"),
    path("session/cancel/", views.CancelSessionView.as_view(), name="cancel_session"),
    path("session/widget/", views.TimerWidgetView.as_view(), name="timer_widget"),
    path("subject/create/", views.SubjectCreateView.as_view(), name="create_subject"),
    path(
        "subject/<int:pk>/delete/",
        views.SubjectDeleteView.as_view(),
        name="delete_subject",
    ),
    path(
        "subject/<int:pk>/complete/",
        views.SubjectCompleteView.as_view(),
        name="complete_subject",
    ),
    path("topic/create/", views.TopicCreateView.as_view(), name="create_topic"),
    path(
        "topic/<int:pk>/update/",
        views.TopicUpdateView.as_view(),
        name="update_topic",
    ),
    path(
        "topic/<int:pk>/delete/",
        views.TopicDeleteView.as_view(),
        name="delete_topic",
    ),
    path(
        "topic/<int:pk>/complete/",
        views.TopicCompleteView.as_view(),
        name="complete_topic",
    ),
    path(
        "weekly-plan/generate/",
        views.WeeklyPlanGenerateView.as_view(),
        name="generate_weekly_plan",
    ),
    path(
        "weekly-plan/item/<int:pk>/toggle/",
        views.WeeklyPlanItemToggleView.as_view(),
        name="toggle_weekly_plan_item",
    ),
    path(
        "weekly-review/",
        views.WeeklyReviewView.as_view(),
        name="weekly_review",
    ),
    path(
        "weekly-review/generate-summary/",
        views.WeeklyReviewGenerateSummaryView.as_view(),
        name="generate_weekly_review_summary",
    ),
    path(
        "weekly-review/export/pdf/",
        views.WeeklyReviewPDFView.as_view(),
        name="weekly_review_pdf",
    ),
]
