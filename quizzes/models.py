from django.db import models
from django.utils import timezone

from exams.models import Question, Test, ExamSection, Subject


class Attempt(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True)
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_submitted = models.BooleanField(default=False)
    total_time_seconds = models.PositiveIntegerField(default=0)
    time_left_seconds = models.PositiveIntegerField(default=0)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    refresh_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.test.title} - Attempt {self.id}"


class AttemptSection(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="sections")
    section = models.ForeignKey(ExamSection, on_delete=models.CASCADE, related_name="attempt_sections")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    time_spent_seconds = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.attempt.id} - {self.section.name}"


class AttemptQuestion(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="questions")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=1)
    selected_option = models.CharField(max_length=1, blank=True)
    is_marked = models.BooleanField(default=False)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("attempt", "question")
        ordering = ["order"]

    def __str__(self):
        return f"{self.attempt.id} - Q{self.order}"


class IntegrityEvent(models.Model):
    EVENT_CHOICES = [
        ("tab_blur", "Tab Blur"),
        ("tab_focus", "Tab Focus"),
        ("refresh", "Refresh"),
        ("copy_blocked", "Copy Blocked"),
        ("right_click", "Right Click"),
        ("visibility", "Visibility Change"),
    ]

    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="integrity_events")
    event_type = models.CharField(max_length=30, choices=EVENT_CHOICES)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.attempt.id} - {self.event_type}"

# Create your models here.
