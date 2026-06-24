import csv
import json
from io import TextIOWrapper

from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Choice, ExamCategory, Exam, Subject, Test, Topic, Question, ExamSection, TestSectionRule


def home(request):
    categories = ExamCategory.objects.filter(is_active=True).prefetch_related("exams")
    featured_tests = Test.objects.filter(is_active=True, mode="mock").select_related("exam")[:6]
    return render(
        request,
        "home.html",
        {
            "categories": categories,
            "featured_tests": featured_tests,
        },
    )


def category_landing(request, category_slug):
    category = get_object_or_404(ExamCategory, slug=category_slug, is_active=True)
    exams = category.exams.filter(is_active=True)
    return render(
        request,
        "exams/category.html",
        {
            "category": category,
            "exams": exams,
        },
    )


def exam_dashboard(request, category_slug, exam_slug):
    exam = get_object_or_404(Exam, slug=exam_slug, is_active=True, category__slug=category_slug)
    practice_tests = exam.tests.filter(is_active=True, mode="practice")[:6]
    mock_tests = exam.tests.filter(is_active=True, mode="mock")[:6]
    return render(
        request,
        "exams/exam_detail.html",
        {
            "exam": exam,
            "practice_tests": practice_tests,
            "mock_tests": mock_tests,
        },
    )


def practice_list(request, category_slug, exam_slug):
    exam = get_object_or_404(Exam, slug=exam_slug, is_active=True, category__slug=category_slug)
    tests = exam.tests.filter(is_active=True, mode="practice")
    return render(
        request,
        "exams/test_list.html",
        {
            "exam": exam,
            "tests": tests,
            "mode": "Practice Quizzes",
        },
    )


def mock_list(request, category_slug, exam_slug):
    exam = get_object_or_404(Exam, slug=exam_slug, is_active=True, category__slug=category_slug)
    tests = exam.tests.filter(is_active=True, mode="mock")
    return render(
        request,
        "exams/test_list.html",
        {
            "exam": exam,
            "tests": tests,
            "mode": "Full Mock Tests",
        },
    )


@staff_member_required
@require_http_methods(["GET", "POST"])
def upload_questions(request):
    status = None
    created = 0
    errors = []
    exams = Exam.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True)
    topics = Topic.objects.select_related("subject")

    if request.method == "POST":
        upload = request.FILES.get("file")
        exam_id = request.POST.get("exam_id")
        subject_id = request.POST.get("subject_id")
        topic_id = request.POST.get("topic_id")
        practice_title = (request.POST.get("practice_title") or "").strip()
        created_test = None

        selected_exam = Exam.objects.filter(id=exam_id).first() if exam_id else None
        selected_subject = Subject.objects.filter(id=subject_id).first() if subject_id else None
        selected_topic = Topic.objects.filter(id=topic_id).first() if topic_id else None

        if not upload:
            errors.append("No file uploaded.")
        else:
            filename = upload.name.lower()
            try:
                if filename.endswith(".json"):
                    data = json.loads(upload.read().decode("utf-8"))
                    if not isinstance(data, list):
                        raise ValueError("JSON must be a list of questions.")
                    created = _import_json_questions(
                        data,
                        errors,
                        selected_subject=selected_subject,
                        selected_topic=selected_topic,
                    )
                elif filename.endswith(".csv"):
                    text_stream = TextIOWrapper(upload.file, encoding="utf-8")
                    reader = csv.DictReader(text_stream)
                    created = _import_csv_questions(
                        reader,
                        errors,
                        selected_subject=selected_subject,
                        selected_topic=selected_topic,
                    )
                else:
                    errors.append("Only .csv or .json files are supported.")
            except Exception as exc:
                errors.append(str(exc))

        if practice_title and selected_exam and selected_subject and selected_topic and not errors:
            created_test = _ensure_practice_test(
                selected_exam,
                selected_subject,
                selected_topic,
                practice_title,
                created,
                errors,
            )

        if not errors:
            if created_test:
                status = f"Imported {created} questions and linked to practice test."
            else:
                status = f"Imported {created} questions successfully."

    return render(
        request,
        "exams/upload_questions.html",
        {
            "status": status,
            "errors": errors,
            "exams": exams,
            "subjects": subjects,
            "topics": topics,
        },
    )


def _get_subject(name, errors, selected_subject=None):
    if selected_subject:
        return selected_subject
    if not name:
        errors.append("Missing subject name.")
        return None
    subject, _ = Subject.objects.get_or_create(name=name)
    return subject


def _get_topic(subject, name, selected_topic=None):
    if selected_topic:
        return selected_topic if subject and selected_topic.subject_id == subject.id else None
    if not subject or not name:
        return None
    topic, _ = Topic.objects.get_or_create(subject=subject, name=name)
    return topic


def _import_json_questions(data, errors, selected_subject=None, selected_topic=None):
    created = 0
    for item in data:
        subject = _get_subject(item.get("subject"), errors, selected_subject=selected_subject)
        if not subject:
            continue
        topic = _get_topic(subject, item.get("topic"), selected_topic=selected_topic)
        text = (item.get("text") or "").strip()
        if not text:
            errors.append("Question text is required.")
            continue
        question, was_created = Question.objects.get_or_create(
            subject=subject,
            topic=topic,
            text=text,
            defaults={
                "difficulty": item.get("difficulty", "easy"),
                "correct_option": item.get("correct_option", "A"),
                "is_active": True,
            },
        )
        if was_created:
            for choice in item.get("choices", []):
                Choice.objects.create(
                    question=question,
                    label=choice.get("label", "A"),
                    text=choice.get("text", ""),
                )
            created += 1
    return created


def _import_csv_questions(reader, errors, selected_subject=None, selected_topic=None):
    created = 0
    for row in reader:
        subject = _get_subject(row.get("subject"), errors, selected_subject=selected_subject)
        if not subject:
            continue
        topic = _get_topic(subject, row.get("topic"), selected_topic=selected_topic)
        text = (row.get("text") or "").strip()
        if not text:
            errors.append("Question text is required.")
            continue
        question, was_created = Question.objects.get_or_create(
            subject=subject,
            topic=topic,
            text=text,
            defaults={
                "difficulty": row.get("difficulty", "easy"),
                "correct_option": row.get("correct_option", "A"),
                "is_active": True,
            },
        )
        if was_created:
            Choice.objects.create(question=question, label="A", text=row.get("option_a", ""))
            Choice.objects.create(question=question, label="B", text=row.get("option_b", ""))
            Choice.objects.create(question=question, label="C", text=row.get("option_c", ""))
            Choice.objects.create(question=question, label="D", text=row.get("option_d", ""))
            created += 1
    return created


def _ensure_practice_test(exam, subject, topic, title, created_count, errors):
    pattern = exam.patterns.first()
    if not pattern:
        errors.append("Exam pattern not found for selected exam.")
        return None
    section = ExamSection.objects.filter(pattern=pattern, subject=subject).first()
    if not section:
        errors.append("Section not found for selected subject.")
        return None
    test, _ = Test.objects.get_or_create(
        exam=exam,
        pattern=pattern,
        title=title,
        defaults={"mode": "practice", "description": f"Topic-wise practice for {topic.name}", "is_active": True},
    )
    TestSectionRule.objects.get_or_create(
        test=test,
        section=section,
        topic=topic,
        defaults={"question_count": max(created_count, 1)},
    )
    return test

# Create your views here.
