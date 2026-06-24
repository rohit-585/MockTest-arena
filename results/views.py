from django.shortcuts import get_object_or_404, render

from quizzes.models import Attempt, AttemptQuestion
from .services import get_or_create_result


def result_detail(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id)
    result = get_or_create_result(attempt)

    attempt_questions = (
        AttemptQuestion.objects
        .filter(attempt=attempt)
        .select_related('question', 'question__subject')
        .prefetch_related('question__choices')
        .order_by('order')
    )

    review_items = []
    for aq in attempt_questions:
        q = aq.question
        is_correct = aq.selected_option == q.correct_option
        is_unattempted = not aq.selected_option
        review_items.append({
            'attempt_question_id': aq.id,
            'question_text': q.text,
            'subject': q.subject.name,
            'choices': list(q.choices.values('label', 'text').order_by('label')),
            'selected_option': aq.selected_option,
            'correct_option': q.correct_option,
            'is_correct': is_correct,
            'is_unattempted': is_unattempted,
            'explanation': q.explanation,
        })

    return render(
        request,
        "results/detail.html",
        {
            "attempt": attempt,
            "result": result,
            "test": attempt.test,
            "review_items": review_items,
        },
    )