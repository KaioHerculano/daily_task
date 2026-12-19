from zoneinfo import available_timezones

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def validate_iana_timezone(value):
    if value not in available_timezones():
        raise ValidationError("Fuso horario invalido.")


class UserProfile(models.Model):
    class PreferredStudyTime(models.TextChoices):
        MORNING = "MORNING", "Morning"
        EVENING = "EVENING", "Evening"
        NIGHT = "NIGHT", "Night"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    weekly_goal = models.PositiveIntegerField(
        default=5, verbose_name="Meta Semanal (dias)"
    )
    weekly_goal_hours = models.PositiveIntegerField(default=10)
    daily_study_minutes_weekday = models.PositiveIntegerField(
        default=60,
        validators=[MinValueValidator(15), MaxValueValidator(1440)],
        verbose_name="Tempo Diário Dias Úteis (minutos)",
    )
    daily_study_minutes_weekend = models.PositiveIntegerField(
        default=60,
        validators=[MinValueValidator(0), MaxValueValidator(1440)],
        verbose_name="Tempo Diário Fim de Semana (minutos)",
    )
    timezone = models.CharField(
        max_length=50,
        default="UTC",
        validators=[validate_iana_timezone],
    )
    preferred_study_time = models.CharField(
        max_length=10,
        choices=PreferredStudyTime.choices,
        default=PreferredStudyTime.MORNING,
    )

    def __str__(self):
        return f"Perfil de {self.user.username}"
