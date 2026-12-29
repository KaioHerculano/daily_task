from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.utils import timezone

from task.exceptions import (
    ActiveSessionExistsError,
    InvalidStateTransitionError,
    InvalidTopicError,
    JournalValidationError,
    SessionNotActiveError,
)
from task.models import SessionPause, StudySession, TaskDay, Topic

from .validators import require_non_empty

ACTIVE_SESSION_STATUSES = [
    StudySession.Status.IN_PROGRESS,
    StudySession.Status.PAUSED,
]


def _get_locked_active_session(user, required=True):
    session = (
        StudySession.objects.select_for_update()
        .filter(user=user, status__in=ACTIVE_SESSION_STATUSES)
        .first()
    )
    if required and not session:
        raise SessionNotActiveError("No active session found.")
    return session


def start_session(user, topic_id, objective_text="", mode=StudySession.Mode.FREE):
    cleaned_objective = require_non_empty(objective_text, "Objective is required.")

    try:
        with transaction.atomic():
            User.objects.select_for_update().filter(pk=user.pk).exists()
            if _get_locked_active_session(user, required=False):
                raise ActiveSessionExistsError(
                    "User already has an active or paused session."
                )

            try:
                topic = Topic.objects.get(
                    id=topic_id,
                    subject__user=user,
                    subject__is_active=True,
                    subject__completed_at__isnull=True,
                    is_active=True,
                    completed_at__isnull=True,
                )
            except (Topic.DoesNotExist, ValueError, TypeError) as exc:
                raise InvalidTopicError("Topic not found.") from exc

            return StudySession.objects.create(
                user=user,
                topic=topic,
                objective_text=cleaned_objective,
                mode=mode,
                status=StudySession.Status.IN_PROGRESS,
                start_time=timezone.now(),
            )
    except IntegrityError as exc:
        raise ActiveSessionExistsError(
            "User already has an active or paused session."
        ) from exc


def pause_session(user):
    with transaction.atomic():
        session = _get_locked_active_session(user)

        if session.status == StudySession.Status.PAUSED:
            raise InvalidStateTransitionError("Session is already paused.")

        session.status = StudySession.Status.PAUSED
        session.save(update_fields=["status"])

        SessionPause.objects.create(
            session=session,
            pause_start=timezone.now(),
        )
        return session


def resume_session(user):
    with transaction.atomic():
        session = _get_locked_active_session(user)

        if session.status == StudySession.Status.IN_PROGRESS:
            raise InvalidStateTransitionError("Session is already in progress.")

        active_pause = session.pauses.filter(pause_end__isnull=True).first()
        if active_pause:
            active_pause.pause_end = timezone.now()
            active_pause.save(update_fields=["pause_end"])

        session.status = StudySession.Status.IN_PROGRESS
        session.save(update_fields=["status"])
        return session


def stop_session(
    user,
    objective_achieved=StudySession.ObjectiveAchieved.PENDING,
    objective_result="",
    learning_note="",
    next_step="",
):
    valid_results = {choice[0] for choice in StudySession.ObjectiveAchieved.choices}
    if objective_achieved not in valid_results:
        raise JournalValidationError("Invalid objective result.")
    cleaned_result = require_non_empty(
        objective_result, "Objective result is required."
    )
    cleaned_note = require_non_empty(learning_note, "Learning note is required.")
    cleaned_next_step = (next_step or "").strip()

    with transaction.atomic():
        session = _get_locked_active_session(user)

        end_time = timezone.now()
        if session.status == StudySession.Status.PAUSED:
            SessionPause.objects.filter(session=session, pause_end__isnull=True).update(
                pause_end=end_time
            )

        StudySession.objects.filter(pk=session.pk).update(
            status=StudySession.Status.COMPLETED,
            end_time=end_time,
            objective_achieved=objective_achieved,
            objective_result=cleaned_result,
            learning_note=cleaned_note,
            next_step=cleaned_next_step,
        )
        session.status = StudySession.Status.COMPLETED
        session.end_time = end_time
        session.objective_achieved = objective_achieved
        session.objective_result = cleaned_result
        session.learning_note = cleaned_note
        session.next_step = cleaned_next_step

        TaskDay.objects.get_or_create(user=user, date=timezone.localdate())

    return session


def delete_active_session(user):
    with transaction.atomic():
        session = _get_locked_active_session(user)
        session.delete()
