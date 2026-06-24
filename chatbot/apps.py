# chatbot/apps.py
from django.apps import AppConfig


class ChatbotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'chatbot'

    def ready(self):
        import chatbot.signals  # noqa: F401 — registers post_save signal for auto-embedding
