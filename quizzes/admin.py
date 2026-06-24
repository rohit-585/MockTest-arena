from django.contrib import admin

from .models import Attempt, AttemptSection, AttemptQuestion, IntegrityEvent


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "test", "user", "started_at", "is_submitted")
    list_filter = ("test", "is_submitted")


@admin.register(AttemptSection)
class AttemptSectionAdmin(admin.ModelAdmin):
    list_display = ("attempt", "section", "subject", "time_spent_seconds")


@admin.register(AttemptQuestion)
class AttemptQuestionAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "order", "selected_option", "is_marked")
    list_filter = ("is_marked",)


@admin.register(IntegrityEvent)
class IntegrityEventAdmin(admin.ModelAdmin):
    list_display = ("attempt", "event_type", "created_at")
    list_filter = ("event_type",)

# Register your models here.
