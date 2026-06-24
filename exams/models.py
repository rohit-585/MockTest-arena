from django.db import models
from django.utils.text import slugify


class ExamCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Exam Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Exam(models.Model):
    category = models.ForeignKey(ExamCategory, on_delete=models.CASCADE, related_name="exams")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    is_banking_only = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Topic(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="topics")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, blank=True)

    class Meta:
        unique_together = ("subject", "name")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.subject.name} - {self.name}"


class ExamPattern(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="patterns")
    name = models.CharField(max_length=120, default="Official Pattern")
    total_marks = models.PositiveIntegerField(default=100)
    total_time_seconds = models.PositiveIntegerField(default=3600)
    negative_marking = models.DecimalField(max_digits=4, decimal_places=2, default=0.25)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.exam.name} - {self.name}"


class ExamSection(models.Model):
    pattern = models.ForeignKey(ExamPattern, on_delete=models.CASCADE, related_name="sections")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=120)
    question_count = models.PositiveIntegerField(default=25)
    marks_per_question = models.DecimalField(max_digits=5, decimal_places=2, default=1.0)
    time_seconds = models.PositiveIntegerField(default=900)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.pattern.exam.name} - {self.name}"


class Test(models.Model):
    MODE_CHOICES = [
        ("practice", "Practice Quiz"),
        ("mock", "Full Mock Test"),
    ]

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="tests")
    pattern = models.ForeignKey(ExamPattern, on_delete=models.CASCADE, related_name="tests")
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    mode = models.CharField(max_length=20, choices=MODE_CHOICES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    shuffle_questions = models.BooleanField(default=True)
    is_premium = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Question(models.Model):
    DIFFICULTY_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="questions")
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="questions")
    text = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="easy")
    correct_option = models.CharField(max_length=1)
    explanation = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.subject.name} - {self.text[:60]}"


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    label = models.CharField(max_length=1)
    text = models.CharField(max_length=500)

    class Meta:
        unique_together = ("question", "label")

    def __str__(self):
        return f"{self.question.id} - {self.label}"


class TestSectionRule(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="rules")
    section = models.ForeignKey(ExamSection, on_delete=models.CASCADE, related_name="rules")
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True)
    difficulty = models.CharField(max_length=10, blank=True)
    question_count = models.PositiveIntegerField(default=10)

    def __str__(self):
        return f"{self.test.title} - {self.section.name}"

# Create your models here.
