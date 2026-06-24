from django.core.management.base import BaseCommand

from exams.models import (
    Choice,
    Exam,
    ExamCategory,
    ExamPattern,
    ExamSection,
    Question,
    Subject,
    Test,
    TestSectionRule,
)


class Command(BaseCommand):
    help = "Seed sample SSC, Railway, Banking data"

    def handle(self, *args, **options):
        self.stdout.write("Seeding exam categories and subjects...")

        categories = {
            "SSC": "SSC exams with latest pattern",
            "Railway": "RRB mock tests and practice quizzes",
            "Banking": "IBPS & SBI mock tests and practice",
        }

        category_objs = {}
        for name, desc in categories.items():
            category_objs[name], _ = ExamCategory.objects.get_or_create(
                name=name, defaults={"description": desc, "is_active": True}
            )

        subjects = [
            ("Quantitative Aptitude", False),
            ("Reasoning", False),
            ("English Language", False),
            ("General Awareness", False),
            ("Computer Awareness", True),
        ]

        subject_objs = {}
        for name, banking_only in subjects:
            subject_objs[name], _ = Subject.objects.get_or_create(
                name=name, defaults={"is_banking_only": banking_only, "is_active": True}
            )

        exam_map = {
            "SSC": ["CGL", "CHSL", "MTS", "GD"],
            "Railway": ["RRB NTPC", "Group D"],
            "Banking": ["IBPS PO", "IBPS Clerk", "SBI PO", "SBI Clerk"],
        }

        for category_name, exam_list in exam_map.items():
            category = category_objs[category_name]
            for exam_name in exam_list:
                exam, _ = Exam.objects.get_or_create(
                    name=f"{category_name} {exam_name}",
                    category=category,
                    defaults={"description": f"{exam_name} full mock tests and quizzes", "is_active": True},
                )

                pattern, _ = ExamPattern.objects.get_or_create(
                    exam=exam,
                    name="Official Pattern",
                    defaults={"total_marks": 100, "total_time_seconds": 3600, "negative_marking": 0.25},
                )

                sections = [
                    ("Quantitative Aptitude", 25, 1, 900, 1),
                    ("Reasoning", 25, 1, 900, 2),
                    ("English Language", 25, 1, 900, 3),
                    ("General Awareness", 25, 1, 900, 4),
                ]
                if category_name == "Banking":
                    sections.append(("Computer Awareness", 20, 1, 600, 5))

                section_objs = []
                for name, count, marks, time_sec, order in sections:
                    section, _ = ExamSection.objects.get_or_create(
                        pattern=pattern,
                        name=name,
                        subject=subject_objs[name],
                        defaults={
                            "question_count": count,
                            "marks_per_question": marks,
                            "time_seconds": time_sec,
                            "order": order,
                        },
                    )
                    section_objs.append(section)

                practice, _ = Test.objects.get_or_create(
                    exam=exam,
                    pattern=pattern,
                    title=f"{exam.name} Practice Quiz 1",
                    defaults={"mode": "practice", "description": "Topic-wise practice quiz", "is_active": True},
                )
                mock, _ = Test.objects.get_or_create(
                    exam=exam,
                    pattern=pattern,
                    title=f"{exam.name} Full Mock 1",
                    defaults={"mode": "mock", "description": "Full length mock test", "is_active": True},
                )

                for sec in section_objs:
                    TestSectionRule.objects.get_or_create(
                        test=practice,
                        section=sec,
                        defaults={"question_count": min(5, sec.question_count)},
                    )
                    TestSectionRule.objects.get_or_create(
                        test=mock,
                        section=sec,
                        defaults={"question_count": min(10, sec.question_count)},
                    )

        self.stdout.write("Seeding sample questions...")

        sample_questions = [
            (
                "Quantitative Aptitude",
                "If 12 x 8 = 96, then 96 / 12 = ?",
                [("A", "8"), ("B", "6"), ("C", "9"), ("D", "10")],
                "A",
            ),
            (
                "Reasoning",
                "Find the odd one out: Circle, Triangle, Square, Cube",
                [("A", "Circle"), ("B", "Triangle"), ("C", "Square"), ("D", "Cube")],
                "D",
            ),
            (
                "English Language",
                "Choose the correct spelling:",
                [("A", "Recieve"), ("B", "Receive"), ("C", "Receeve"), ("D", "Recive")],
                "B",
            ),
            (
                "General Awareness",
                "The capital of India is:",
                [("A", "Mumbai"), ("B", "Chennai"), ("C", "New Delhi"), ("D", "Kolkata")],
                "C",
            ),
            (
                "Computer Awareness",
                "CPU stands for:",
                [("A", "Central Processing Unit"), ("B", "Control Power Unit"), ("C", "Central Print Unit"), ("D", "Compute Power Unit")],
                "A",
            ),
        ]

        for subject_name, text, choices, correct in sample_questions:
            question, created = Question.objects.get_or_create(
                subject=subject_objs[subject_name],
                text=text,
                defaults={"difficulty": "easy", "correct_option": correct, "is_active": True},
            )
            if created:
                for label, choice_text in choices:
                    Choice.objects.create(question=question, label=label, text=choice_text)

        self.stdout.write(self.style.SUCCESS("Seed data created successfully."))
