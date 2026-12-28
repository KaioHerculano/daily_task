from task.exceptions import JournalValidationError


def require_non_empty(value, message):
    cleaned = (value or "").strip()
    if not cleaned:
        raise JournalValidationError(message)
    return cleaned
