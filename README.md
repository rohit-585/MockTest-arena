# MockTest Arena

Django-based competitive exam preparation platform for SSC, Railway, and Banking exams.

## Features
- AI-powered chatbot (Google Gemini + RAG with ChromaDB)
- Full mock tests and practice quizzes with anti-cheating
- Typing speed test (WPM tracking)
- Google OAuth + password authentication
- Razorpay payment gateway for premium tests
- Post-exam AI explanations for wrong answers

## Tech Stack
Django 6.0.5 | Python 3.14 | MySQL 8.0 | ChromaDB | Google Gemini API | Razorpay

## Setup
1. Clone the repo
2. Create `.env` file with your API keys (see `.env.example`)
3. `pip install -r requirements.txt`
4. `python manage.py migrate`
5. `python manage.py runserver`
