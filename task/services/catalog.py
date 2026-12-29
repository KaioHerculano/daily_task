from django.db import transaction
from django.utils import timezone

from task.exceptions import (
    InvalidStateTransitionError,
    InvalidTopicError,
    JournalValidationError,
)
from task.models import StudySession, Subject, Topic

from .sessions import ACTIVE_SESSION_STATUSES
from .validators import require_non_empty


def delete_topic(user, topic_id):
    topic = Topic.objects.filter(id=topic_id, subject__user=user).first()
    if not topic:
        raise InvalidTopicError("Topic not found.")
    if topic.sessions.exists():
        Topic.objects.filter(pk=topic.pk).update(is_active=False)
        topic.is_active = False
        return topic, "deactivated"
    topic.delete()
    return topic, "deleted"


def delete_subject(user, subject_id):
    subject = Subject.objects.filter(id=subject_id, user=user).first()
    if not subject:
        raise InvalidTopicError("Subject not found.")
    has_history = StudySession.objects.filter(topic__subject=subject).exists()
    if has_history:
        with transaction.atomic():
            Subject.objects.filter(pk=subject.pk).update(is_active=False)
            Topic.objects.filter(subject=subject).update(is_active=False)
        subject.is_active = False
        return subject, "deactivated"
    subject.delete()
    return subject, "deleted"


def complete_topic(user, topic_id, completion_summary):
    cleaned_summary = require_non_empty(
        completion_summary, "Completion summary is required."
    )

    topic = Topic.objects.filter(
        id=topic_id,
        subject__user=user,
        subject__is_active=True,
        subject__completed_at__isnull=True,
        is_active=True,
    ).first()
    if not topic:
        raise InvalidTopicError("Topic not found.")
    if topic.completed_at:
        raise InvalidStateTransitionError("Topic is already completed.")
    has_active_session = StudySession.objects.filter(
        topic=topic,
        status__in=ACTIVE_SESSION_STATUSES,
    ).exists()
    if has_active_session:
        raise InvalidStateTransitionError("Topic has an active session.")

    completed_at = timezone.now()
    Topic.objects.filter(pk=topic.pk).update(
        completed_at=completed_at,
        completion_summary=cleaned_summary,
    )
    topic.completed_at = completed_at
    topic.completion_summary = cleaned_summary
    return topic


def update_topic(user, topic_id, name, priority=None):
    cleaned_name = require_non_empty(name, "Topic name is required.")

    topic = Topic.objects.filter(
        id=topic_id,
        subject__user=user,
        is_active=True,
    ).first()
    if not topic:
        raise InvalidTopicError("Topic not found.")

    update_fields = {"name": cleaned_name}
    if priority:
        if priority not in Topic.Priority.values:
            raise JournalValidationError("Invalid priority.")
        update_fields["priority"] = priority

    Topic.objects.filter(pk=topic.pk).update(**update_fields)
    topic.name = cleaned_name
    if priority:
        topic.priority = priority
    return topic


def complete_subject(user, subject_id, completion_summary):
    cleaned_summary = require_non_empty(
        completion_summary, "Completion summary is required."
    )

    subject = Subject.objects.filter(id=subject_id, user=user, is_active=True).first()
    if not subject:
        raise InvalidTopicError("Subject not found.")
    if subject.completed_at:
        raise InvalidStateTransitionError("Subject is already completed.")
    has_active_session = StudySession.objects.filter(
        topic__subject=subject,
        status__in=ACTIVE_SESSION_STATUSES,
    ).exists()
    if has_active_session:
        raise InvalidStateTransitionError("Subject has an active session.")

    completed_at = timezone.now()
    with transaction.atomic():
        Subject.objects.filter(pk=subject.pk).update(
            completed_at=completed_at,
            completion_summary=cleaned_summary,
        )
        Topic.objects.filter(
            subject=subject,
            is_active=True,
            completed_at__isnull=True,
        ).update(completed_at=completed_at)
    subject.completed_at = completed_at
    subject.completion_summary = cleaned_summary
    return subject
