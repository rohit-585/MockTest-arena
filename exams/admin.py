from django.contrib import admin

from .models import (
    ExamCategory,
    Exam,
    Subject,
    Topic,
    ExamPattern,
    ExamSection,
    Test,
    Question,
    Choice,
    TestSectionRule,
)


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4


@admin.register(ExamCategory)
class ExamCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "is_active")
    list_filter = ("category", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "is_banking_only", "is_active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "subject")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(ExamPattern)
class ExamPatternAdmin(admin.ModelAdmin):
    list_display = ("exam", "name", "total_marks", "total_time_seconds", "negative_marking", "is_active")
    list_filter = ("exam", "is_active")


@admin.register(ExamSection)
class ExamSectionAdmin(admin.ModelAdmin):
    list_display = ("pattern", "name", "subject", "question_count", "time_seconds", "order")
    list_filter = ("pattern", "subject")


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = ("title", "exam", "mode", "is_active", "is_premium")
    list_filter = ("exam", "mode", "is_active", "is_premium")
    prepopulated_fields = {"slug": ("title",)}
    actions = ["mark_as_premium", "mark_as_free"]

    def mark_as_premium(self, request, queryset):
        updated = queryset.update(is_premium=True)
        self.message_user(request, f"{updated} test(s) marked as premium.")
    mark_as_premium.short_description = "Mark selected tests as PREMIUM"

    def mark_as_free(self, request, queryset):
        updated = queryset.update(is_premium=False)
        self.message_user(request, f"{updated} test(s) marked as FREE.")
    mark_as_free.short_description = "Mark selected tests as FREE"


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "topic", "difficulty", "is_active")
    list_filter = ("subject", "difficulty", "is_active")
    search_fields = ("text",)
    inlines = [ChoiceInline]


@admin.register(TestSectionRule)
class TestSectionRuleAdmin(admin.ModelAdmin):
    list_display = ("test", "section", "topic", "difficulty", "question_count")

# Register your models here.
