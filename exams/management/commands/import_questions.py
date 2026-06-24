import csv
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from exams.models import Choice, Question, Subject, Topic


class Command(BaseCommand):
    help = "Import questions from CSV or JSON"

    def add_arguments(self, parser):
        parser.add_argument("file_path", type=str)

    def handle(self, *args, **options):
        file_path = Path(options["file_path"])
        if not file_path.exists():
            raise CommandError("File not found")

        if file_path.suffix.lower() == ".json":
            self._import_json(file_path)
        elif file_path.suffix.lower() == ".csv":
            self._import_csv(file_path)
        else:
            raise CommandError("Supported formats: .json, .csv")

        self.stdout.write(self.style.SUCCESS("Import completed."))

    def _import_json(self, file_path):
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise CommandError("JSON must be a list of question objects")

        for item in data:
            subject = self._get_subject(item.get("subject"))
            topic = self._get_topic(subject, item.get("topic"))
            question, created = Question.objects.get_or_create(
                subject=subject,
                topic=topic,
                text=item.get("text", "").strip(),
                defaults={
                    "difficulty": item.get("difficulty", "easy"),
                    "correct_option": item.get("correct_option", "A"),
                    "is_active": True,
                },
            )
            if created:
                for choice in item.get("choices", []):
                    Choice.objects.create(
                        question=question,
                        label=choice.get("label", "A"),
                        text=choice.get("text", ""),
                    )

    def _import_csv(self, file_path):
        with file_path.open(newline="", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                subject = self._get_subject(row.get("subject"))
                topic = self._get_topic(subject, row.get("topic"))
                question, created = Question.objects.get_or_create(
                    subject=subject,
                    topic=topic,
                    text=(row.get("text") or "").strip(),
                    defaults={
                        "difficulty": row.get("difficulty", "easy"),
                        "correct_option": row.get("correct_option", "A"),
                        "is_active": True,
                    },
                )
                if created:
                    Choice.objects.create(question=question, label="A", text=row.get("option_a", ""))
                    Choice.objects.create(question=question, label="B", text=row.get("option_b", ""))
                    Choice.objects.create(question=question, label="C", text=row.get("option_c", ""))
                    Choice.objects.create(question=question, label="D", text=row.get("option_d", ""))

    def _get_subject(self, name):
        if not name:
            raise CommandError("Subject is required")
        subject, _ = Subject.objects.get_or_create(name=name)
        return subject

    def _get_topic(self, subject, name):
        if not name:
            return None
        topic, _ = Topic.objects.get_or_create(subject=subject, name=name)
        return topic
