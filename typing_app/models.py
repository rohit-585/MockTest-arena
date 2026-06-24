# typing/models.py
from django.db import models
from django.contrib.auth.models import User


class TypingResult(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='typing_results')
    wpm         = models.PositiveIntegerField()
    accuracy    = models.PositiveIntegerField(help_text="Accuracy percentage, 0-100")
    errors      = models.PositiveIntegerField(default=0)
    correct_chars = models.PositiveIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(default=60)
    difficulty  = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy')
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.wpm} WPM ({self.accuracy}%) - {self.created_at:%Y-%m-%d}"
