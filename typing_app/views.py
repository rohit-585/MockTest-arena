# typing/views.py
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required

from .models import TypingResult


def typing_test_view(request):
    return render(request, 'typing_app/typing_test.html')


@csrf_exempt
@require_http_methods(["POST"])
def save_result(request):
    """
    Save a typing test result.
    Called from script.js after finishTest() completes.
    POST body (JSON): { wpm, accuracy, errors, correct_chars, duration, difficulty }
    """
    if not request.user.is_authenticated:
        # Allow anonymous users to take the test, just don't save history
        return JsonResponse({'saved': False, 'reason': 'not_logged_in'})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    try:
        result = TypingResult.objects.create(
            user=request.user,
            wpm=int(data.get('wpm', 0)),
            accuracy=int(data.get('accuracy', 0)),
            errors=int(data.get('errors', 0)),
            correct_chars=int(data.get('correct_chars', 0)),
            duration_seconds=int(data.get('duration', 60)),
            difficulty=data.get('difficulty', 'easy'),
        )
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({
        'saved': True,
        'id': result.id,
        'wpm': result.wpm,
        'accuracy': result.accuracy,
    })


@login_required
def history(request):
    """Return the user's last 30 typing test results as JSON."""
    results = TypingResult.objects.filter(user=request.user)[:30]
    data = [
        {
            'wpm': r.wpm,
            'accuracy': r.accuracy,
            'errors': r.errors,
            'difficulty': r.difficulty,
            'date': r.created_at.isoformat(),
            'duration': r.duration_seconds,
        }
        for r in results
    ]
    return JsonResponse({'history': data})
