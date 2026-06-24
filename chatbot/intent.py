# chatbot/intent.py
# Intent detector for MockTest Arena chatbot
# Same as your working version — RAG doesn't change intent detection,
# it changes HOW context is retrieved for quiz/study intents.

INTENT_KEYWORDS = {
    'quiz': [
        'question', 'answer', 'wrong', 'hint', 'why is', 'explain this',
        'correct option', 'choice', 'option', 'q1', 'q2', 'q3', 'q4',
        'mark', 'negative', 'easy', 'medium', 'hard', 'difficulty',
        'similar question', 'similar questions', 'more questions',
        'related questions', 'practice more',
    ],

    'general': [
        'reset', 'password', 'forgot', 'login', 'logout', 'sign in',
        'register', 'account', 'profile', 'username', 'email',
        'how do i', 'where is', 'where can', 'how to',
        'not working', 'error', 'bug', 'loading', 'page', 'timer',
        'submit', 'browser', 'problem', 'issue', 'glitch', 'help',
        'contact', 'support', 'delete account', 'change',
    ],

    'study': [
        'explain', 'what is', 'how does', 'what are',
        'summary', 'flashcard', 'study plan', 'concept', 'chapter',
        'topic', 'subject', 'syllabus', 'prepare', 'learn', 'understand',
        'ssc', 'railway', 'banking', 'revision',
    ],

    'payment': [
        'payment', 'refund', 'billing', 'plan', 'price', 'subscription',
        'charge', 'invoice', 'premium', 'upgrade', 'fee', 'cost',
    ],

    'typing': [
        'typing', 'wpm', 'words per minute', 'typing test',
        'typing speed', 'accuracy', 'keystrokes',
    ],
}

# general checked before study — "how do i reset my password" must not
# match study's "how does"
INTENT_ORDER = ['quiz', 'general', 'payment', 'typing', 'study']


def detect_intent(message: str) -> str:
    m = message.lower()
    for intent in INTENT_ORDER:
        keywords = INTENT_KEYWORDS[intent]
        if any(kw in m for kw in keywords):
            return intent
    return 'general'
