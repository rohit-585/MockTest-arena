from decimal import Decimal

from .models import Result


def calculate_result(attempt):
    test = attempt.test
    pattern = test.pattern
    negative = Decimal(pattern.negative_marking)
    questions = list(attempt.questions.select_related("question", "question__subject"))

    correct = 0
    incorrect = 0
    unattempted = 0
    score = Decimal("0")

    section_map = {sec.subject_id: sec for sec in pattern.sections.all()}
    section_stats = {}

    for aq in questions:
        selected = aq.selected_option.strip().upper() if aq.selected_option else ""
        q = aq.question
        section = section_map.get(q.subject_id)
        section_key = str(section.id) if section else "general"
        section_stats.setdefault(
            section_key,
            {
                "section_name": section.name if section else q.subject.name,
                "correct": 0,
                "incorrect": 0,
                "unattempted": 0,
                "time_spent_seconds": 0,
                "marks_per_question": float(section.marks_per_question) if section else 1.0,
            },
        )

        if not selected:
            unattempted += 1
            section_stats[section_key]["unattempted"] += 1
            continue

        if selected == (q.correct_option or "").upper():
            correct += 1
            section_stats[section_key]["correct"] += 1
            marks = Decimal(str(section.marks_per_question if section else 1))
            score += marks
        else:
            incorrect += 1
            section_stats[section_key]["incorrect"] += 1
            marks = Decimal(str(section.marks_per_question if section else 1))
            score -= negative * marks

    total_answered = correct + incorrect
    accuracy = (Decimal(correct) / Decimal(total_answered) * 100) if total_answered else Decimal("0")

    return {
        "score": score,
        "accuracy": accuracy,
        "correct": correct,
        "incorrect": incorrect,
        "unattempted": unattempted,
        "section_stats": section_stats,
    }


def get_or_create_result(attempt):
    existing = getattr(attempt, "result", None)
    if existing:
        return existing

    computed = calculate_result(attempt)
    result = Result.objects.create(
        attempt=attempt,
        score=computed["score"],
        accuracy=computed["accuracy"],
        correct_count=computed["correct"],
        incorrect_count=computed["incorrect"],
        unattempted_count=computed["unattempted"],
        section_stats=computed["section_stats"],
    )
    return result
