# MockTest Arena (Django)

## Quick Start
1. Create virtualenv and install Django:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install django
   ```
2. Migrate DB:
   ```bash
   python manage.py migrate
   ```
3. Seed sample data:
   ```bash
   python manage.py seed_mock_data
   ```
4. Run server:
   ```bash
   python manage.py runserver
   ```

## Core Apps
- `exams`: categories, exams, subjects, patterns, sections, tests, questions
- `quizzes`: attempts, integrity events, live test engine
- `results`: scorecards and analytics
- `accounts`: placeholder (optional auth later)

## Bulk Import
CSV:
```bash
python manage.py import_questions data/questions.csv
```

CSV headers:
```
subject,topic,text,option_a,option_b,option_c,option_d,correct_option,difficulty
```

JSON:
```bash
python manage.py import_questions data/questions.json
```

JSON example:
```json
[
  {
    "subject": "Quantitative Aptitude",
    "topic": "Percentages",
    "text": "20% of 150 is?",
    "difficulty": "easy",
    "correct_option": "B",
    "choices": [
      {"label": "A", "text": "20"},
      {"label": "B", "text": "30"},
      {"label": "C", "text": "40"},
      {"label": "D", "text": "50"}
    ]
  }
]
```

## Production Notes
- Use `DJANGO_SECRET_KEY` env var
- Set `DJANGO_DEBUG=0` and `DJANGO_ALLOWED_HOSTS=yourdomain.com`
- Configure PostgreSQL in `settings.py` for production
- Run `collectstatic` to build static files

## No-Login Mode
Users can start mock tests without login. Optional auth can be added later in `accounts` app.
