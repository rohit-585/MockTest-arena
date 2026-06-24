import json
import random

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from exams.models import Test, Question
from results.services import get_or_create_result

from .models import Attempt, AttemptQuestion, AttemptSection, IntegrityEvent


def _build_attempt_questions(test):
    selected_ids = set()
    attempt_items = []
    pattern = test.pattern

    for rule in test.rules.select_related("section", "topic").all():
        pool = Question.objects.filter(subject=rule.section.subject, is_active=True)
        if rule.topic_id:
            pool = pool.filter(topic=rule.topic)
        if rule.difficulty:
            pool = pool.filter(difficulty=rule.difficulty)

        pool = list(pool.exclude(id__in=selected_ids))
        count = min(rule.question_count, len(pool))
        if count <= 0:
            continue
        picked = random.sample(pool, count)
        for q in picked:
            selected_ids.add(q.id)
            attempt_items.append(q)

    if not attempt_items:
        for section in pattern.sections.select_related("subject").all():
            pool = list(
                Question.objects.filter(subject=section.subject, is_active=True).exclude(id__in=selected_ids)
            )
            count = min(section.question_count, len(pool))
            if count <= 0:
                continue
            picked = random.sample(pool, count)
            for q in picked:
                selected_ids.add(q.id)
                attempt_items.append(q)

    if test.shuffle_questions:
        random.shuffle(attempt_items)

    return attempt_items


def start_test(request, test_slug):
    test = get_object_or_404(Test, slug=test_slug, is_active=True)
    session_key = f"attempt_{test.id}"
    existing_id = request.session.get(session_key)
    if existing_id:
        existing = Attempt.objects.filter(id=existing_id, test=test, is_submitted=False).first()
        if existing:
            return redirect("take_test", attempt_id=existing.id)
        
    if test.is_premium:
        if not request.user.is_authenticated:  
            return redirect(f"/accounts/login/?next=/quiz/start/{test.slug}/")
        from payments.models import TestAccess
        if not TestAccess.objects.filter(user=request.user, test=test).exists():
            return redirect("payment_checkout", test_slug=test.slug)

    total_time = test.pattern.total_time_seconds if test.mode == "mock" else 0
    attempt = Attempt.objects.create(
        test=test,
        total_time_seconds=total_time,
        time_left_seconds=total_time,
        last_seen_at=timezone.now(),
    )

    for section in test.pattern.sections.select_related("subject").all():
        AttemptSection.objects.create(
            attempt=attempt,
            section=section,
            subject=section.subject,
            time_spent_seconds=0,
        )

    questions = _build_attempt_questions(test)
    if not questions:
        attempt.delete()
        return render(request, "quizzes/no_questions.html", {"test": test})
    for index, q in enumerate(questions, start=1):
        AttemptQuestion.objects.create(attempt=attempt, question=q, order=index)

    request.session[session_key] = attempt.id
    return redirect("take_test", attempt_id=attempt.id)


def take_test(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id)
    if attempt.is_submitted:
        return redirect("result_detail", attempt_id=attempt.id)
    attempt.refresh_count += 1
    attempt.last_seen_at = timezone.now()
    attempt.save(update_fields=["refresh_count", "last_seen_at"])
    if attempt.refresh_count > 1:
        IntegrityEvent.objects.create(
            attempt=attempt,
            event_type="refresh",
            details=f"Refresh count: {attempt.refresh_count}",
        )
    test = attempt.test
    questions = (
        AttemptQuestion.objects.filter(attempt=attempt)
        .select_related("question", "question__subject")
        .prefetch_related("question__choices")
    )
    sections = attempt.sections.select_related("section", "subject")

    payload_questions = []
    payload_sections = []
    for aq in questions:
        payload_questions.append(
            {
                "id": aq.question.id,
                "attemptQuestionId": aq.id,
                "order": aq.order,
                "text": aq.question.text,
                "subject": aq.question.subject.name,
                "selected": aq.selected_option,
                "marked": aq.is_marked,
                "choices": [{"label": c.label, "text": c.text} for c in aq.question.choices.all()],
            }
        )

    for sec in sections:
        payload_sections.append(
            {
                "id": sec.section.id,
                "name": sec.section.name,
                "subject": sec.subject.name,
                "timeSeconds": sec.section.time_seconds,
                "timeSpent": sec.time_spent_seconds,
            }
        )

    context = {
        "attempt": attempt,
        "test": test,
        "sections": sections,
        "questions": questions,
        "payload": json.dumps(
            {
                "attemptId": attempt.id,
                "totalTime": attempt.total_time_seconds,
                "timeLeft": attempt.time_left_seconds,
                "isMock": test.mode == "mock",
                "questions": payload_questions,
                "sections": payload_sections,
            }
        ),
    }
    return render(request, "quizzes/test_live.html", context)


def save_answer(request, attempt_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    attempt = get_object_or_404(Attempt, id=attempt_id, is_submitted=False)
    question_id = request.POST.get("question_id")
    selected = (request.POST.get("selected_option") or "").upper().strip()
    time_left = request.POST.get("time_left_seconds")
    section_id = request.POST.get("section_id")
    section_time = request.POST.get("section_time_spent")

    aq = get_object_or_404(AttemptQuestion, attempt=attempt, question_id=question_id)
    aq.selected_option = selected
    aq.answered_at = timezone.now()
    aq.save(update_fields=["selected_option", "answered_at"])

    if time_left is not None and time_left.isdigit():
        attempt.time_left_seconds = int(time_left)
        attempt.last_seen_at = timezone.now()
        attempt.save(update_fields=["time_left_seconds", "last_seen_at"])

    if section_id and section_time and section_time.isdigit():
        AttemptSection.objects.filter(attempt=attempt, section_id=section_id).update(
            time_spent_seconds=int(section_time)
        )

    return JsonResponse({"status": "saved"})


def mark_review(request, attempt_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    attempt = get_object_or_404(Attempt, id=attempt_id, is_submitted=False)
    question_id = request.POST.get("question_id")
    marked = request.POST.get("is_marked") == "true"
    aq = get_object_or_404(AttemptQuestion, attempt=attempt, question_id=question_id)
    aq.is_marked = marked
    aq.save(update_fields=["is_marked"])
    return JsonResponse({"status": "marked"})


def submit_test(request, attempt_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    attempt = get_object_or_404(Attempt, id=attempt_id, is_submitted=False)
    attempt.is_submitted = True
    attempt.ended_at = timezone.now()
    attempt.save(update_fields=["is_submitted", "ended_at"])

    result = get_or_create_result(attempt)
    return JsonResponse({"status": "submitted", "result_url": f"/results/{attempt.id}/"})


@csrf_exempt
def log_integrity_event(request, attempt_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    attempt = get_object_or_404(Attempt, id=attempt_id)
    event_type = request.POST.get("event_type", "visibility")
    details = request.POST.get("details", "")
    IntegrityEvent.objects.create(attempt=attempt, event_type=event_type, details=details)
    return JsonResponse({"status": "logged"})

# Create your views here.
