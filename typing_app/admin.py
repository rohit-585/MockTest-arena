# typing/admin.py
from django.contrib import admin
from .models import TypingResult


@admin.register(TypingResult)
class TypingResultAdmin(admin.ModelAdmin):
    list_display = ('user', 'wpm', 'accuracy', 'difficulty', 'duration_seconds', 'created_at')
    list_filter = ('difficulty', 'created_at')
    search_fields = ('user__username',)
