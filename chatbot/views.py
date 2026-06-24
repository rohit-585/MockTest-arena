# chatbot/views.py
# RAG-based chatbot for MockTest Arena.
# For 'quiz' and 'study' intents, every message retrieves relevant
# questions from ChromaDB via semantic search before calling Gemini.

import json
import os
import traceback

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .intent import detect_intent
from .prompts import build_prompt
from .models import ChatMessage
from .rag import retrieve_relevant_questions, build_retrieved_context
from typing_app.models import TypingResult
from payments.models import Payment


import google.generativeai as genai

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
genai.configure(api_key=GEMINI_API_KEY)

if not GEMINI_API_KEY:
    print("WARNING: GEMINI_API_KEY is not set. Chatbot will not work.")


def _build_quiz_context(context: dict) -> str:
    """Build current-question context string (live test page only)."""
    parts = []
    if context.get('question_text'):
        parts.append(f"Question: {context['question_text']}")
    if context.get('subject'):
        parts.append(f"Subject: {context['subject']}")
    if context.get('topic'):
        parts.append(f"Topic: {context['topic']}")
    if context.get('difficulty'):
        parts.append(f"Difficulty: {context['difficulty']}")
    if context.get('choices'):
        options = ', '.join([f"{c['label']}: {c['text']}" for c in context['choices']])
        parts.append(f"Options: {options}")
    if context.get('selected_option'):
        parts.append(f"Student selected: {context['selected_option']}")
    if context.get('correct_option'):
        parts.append(f"Correct answer: {context['correct_option']}")
    if context.get('explanation'):
        parts.append(f"Explanation: {context['explanation']}")
    return '\n'.join(parts) if parts else ''


def _get_weak_topics(user) -> str:
    if not user or not user.is_authenticated:
        return 'Not identified yet'
    try:
        from quizzes.models import Attempt
        latest = (
            Attempt.objects
            .filter(user=user, is_submitted=True)
            .select_related('result')
            .order_by('-ended_at')
            .first()
        )
        if not latest or not hasattr(latest, 'result'):
            return 'No completed tests yet'
        stats = latest.result.section_stats
        weak = []
        for section_id, data in stats.items():
            total = data.get('correct', 0) + data.get('incorrect', 0) + data.get('unattempted', 0)
            correct = data.get('correct', 0)
            if total > 0 and (correct / total * 100) < 50:
                weak.append(f"{data.get('section_name', 'Unknown')} ({correct/total*100:.0f}% accuracy)")
        return ', '.join(weak) if weak else 'All sections performing well'
    except Exception:
        return 'Not available'


def _call_gemini(system_prompt: str, history: list, user_message: str) -> str:
    model = genai.GenerativeModel(
        model_name='gemini-2.5-flash',
        system_instruction=system_prompt,
    )
    gemini_history = []
    for h in history:
        role = 'user' if h.get('role') == 'user' else 'model'
        if h.get('content'):
            gemini_history.append({'role': role, 'parts': [h['content']]})

    chat = model.start_chat(history=gemini_history)
    response = chat.send_message(user_message)
    return response.text.strip()


@csrf_exempt
@require_http_methods(["POST"])
def chat_view(request):

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    user_message = data.get('message', '').strip()
    if not user_message:
        return JsonResponse({'error': 'Empty message'}, status=400)

    history = data.get('history', [])
    context = data.get('context', {})

    # ── Exam integrity: block chatbot during mock tests, and on unanswered
    #    practice questions ──────────────────────────────────────────────
    attempt_question_id = context.get('attempt_question_id')
    if attempt_question_id:
        from quizzes.models import AttemptQuestion
        try:
            aq_check = AttemptQuestion.objects.select_related('attempt__test').get(id=attempt_question_id)

            if aq_check.attempt.test.mode == 'mock' and not aq_check.attempt.is_submitted:
                return JsonResponse({
                    'error': 'The chatbot is disabled during mock tests to keep the exam fair. You can use it after submitting your test.'
                        }, status=403)

            if not aq_check.selected_option:
                return JsonResponse({
                    'error': "Try answering this question first — I can help explain it once you've submitted an answer."
                }, status=403)

        except AttemptQuestion.DoesNotExist:
            pass

    if not GEMINI_API_KEY:
        return JsonResponse({'error': 'GEMINI_API_KEY is not set in settings.py'}, status=500)

    # ── Detect intent ────────────────────────────────────────────────────────
    intent = detect_intent(user_message)

    # ── Enrich context from current live-test question (if present) ─────────
    question_id = None
    if context.get('attempt_question_id'):
        try:
            from quizzes.models import AttemptQuestion
            aq = AttemptQuestion.objects.select_related(
                'question', 'question__subject', 'question__topic'
            ).get(id=context['attempt_question_id'])
            q = aq.question
            choices = list(q.choices.values('label', 'text').order_by('label'))
            context.update({
                'question_text':   q.text,
                'subject':         q.subject.name,
                'topic':           q.topic.name if q.topic else '',
                'difficulty':      q.difficulty,
                'choices':         choices,
                'selected_option': aq.selected_option,
                'correct_option':  q.correct_option,
                'explanation':     q.explanation,
            })
            question_id = q.id
        except Exception:
            pass

    # ── RAG retrieval — runs for EVERY quiz/study message ────────────────────
    if intent in ('quiz', 'study'):
        # Use the current question text as the search query if available,
        # otherwise use the user's message itself.
        search_text = context.get('question_text') or user_message
        relevant = retrieve_relevant_questions(
            search_text,
            n_results=4,
            exclude_id=question_id,
        )
        context['retrieved_context'] = build_retrieved_context(relevant)
    else:
        context['retrieved_context'] = ''

    if intent == 'quiz':
        context['quiz_context'] = _build_quiz_context(context)

    if intent == 'study':
        context.setdefault('weak_topics', _get_weak_topics(request.user))

    if intent == 'typing' and request.user.is_authenticated:
        latest = TypingResult.objects.filter(user=request.user).first()
        if latest:
            context['typing_stats'] = (
                f"{latest.wpm} WPM, {latest.accuracy}% accuracy, "
                f"difficulty: {latest.difficulty} (most recent test)"
            )
        else:
            context['typing_stats'] = 'No typing tests taken yet — encourage them to try one at /typing/'

    if intent == 'payment' and request.user.is_authenticated:
        paid = Payment.objects.filter(
        user=request.user,
        status='paid'
            ).select_related('test').order_by('-paid_at')
        if paid.exists():
            history_lines = [
                f"- {p.test.title} (₹{p.amount // 100}, paid on {p.paid_at.strftime('%d %b %Y')})"
                for p in paid
        ]
            context['payment_history'] = '\n'.join(history_lines)
        else:
            context['payment_history'] = 'No purchases yet'

    # ── Build system prompt ──────────────────────────────────────────────────
    system_prompt = build_prompt(intent, context)

    # ── Call Gemini ──────────────────────────────────────────────────────────
    try:
        reply = _call_gemini(system_prompt, history[-6:], user_message)
    except Exception as e:
        traceback.print_exc()
        error_str = str(e)
        if 'ResourceExhausted' in error_str or '429' in error_str:
            return JsonResponse({
                'error': 'The chatbot is receiving too many requests right now. Please wait a minute and try again.'
            }, status=429)
        return JsonResponse({'error': f'Gemini error: {error_str}'}, status=500)

    # ── Save chat history ─────────────────────────────────────────────────────
    if request.user.is_authenticated:
        try:
            ChatMessage.objects.create(
                user=request.user,
                intent=intent,
                user_message=user_message,
                bot_reply=reply,
            )
        except Exception:
            pass

    return JsonResponse({'reply': reply, 'intent': intent})