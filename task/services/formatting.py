def format_duration_minutes(total_minutes):
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"{hours}h{minutes:02d}min"
    if hours:
        return f"{hours}h"
    return f"{minutes}min"


def format_duration_hours(value):
    return format_duration_minutes(int(round(value * 60)))
