# Project Status (MockTest Arena)

## Current Features
- Django apps: `accounts`, `exams`, `quizzes`, `results`
- Mock test engine: timers, auto-save, palette, mark-for-review, auto-submit
- Anti-cheat logs: tab blur/focus, refresh, copy/right-click block
- Results: scorecard, accuracy, section stats
- Admin upload UI: `/admin/upload-questions/` (CSV + JSON)
- Templates + static UI ready

## Key Commands
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py seed_mock_data
python manage.py runserver
```

## Useful URLs
- Home: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`
- Upload: `http://127.0.0.1:8000/admin/upload-questions/`

## Data Templates
- Questions: `data/questions_template.csv`
- Sample Questions: `data/questions_sample.csv`
- Practice Set Simple: `data/practice_set_simple.csv`
- Practice Test Template: `data/practice_test_template.csv`
- Mock Test Template: `data/mock_test_template.csv`

## Notes
- Topic-wise practice requires `Test Section Rule` with topic set.
- Upload UI can auto-link to practice set if exam/subject/topic/title selected.
