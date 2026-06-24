# chatbot/models.py
from django.db import models
from django.contrib.auth.models import User


class ChatMessage(models.Model):
    INTENT_CHOICES = [
        ('quiz',    'Quiz helper'),
        ('study',   'Study assistant'),
        ('general', 'General / Technical'),
        ('payment', 'Payment'),
        ('typing',  'Typing'),
    ]

    user         = models.ForeignKey(User, on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='chat_messages')
    intent       = models.CharField(max_length=20, choices=INTENT_CHOICES, default='general')
    user_message = models.TextField()
    bot_reply    = models.TextField()
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        user_str = self.user.username if self.user else 'anonymous'
        return f"{user_str} [{self.intent}] — {self.created_at:%Y-%m-%d %H:%M}"
