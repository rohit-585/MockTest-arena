from django.contrib import admin

from .models import Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "score", "accuracy", "created_at")

# Register your models here.
