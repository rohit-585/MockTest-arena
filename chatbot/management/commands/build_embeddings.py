# chatbot/management/commands/build_embeddings.py
#
# Run ONCE to embed all existing questions, and again after bulk uploads
# (bulk_create skips the post_save signal).
#
# Usage:
#   python manage.py build_embeddings

import os
import time
from django.core.management.base import BaseCommand
from django.conf import settings

import chromadb
import google.generativeai as genai

from exams.models import Question

CHROMA_PATH      = os.path.join(settings.BASE_DIR, 'chroma_db')
COLLECTION_NAME  = 'mocktest_questions'
EMBEDDING_MODEL  = 'models/text-embedding-004'


class Command(BaseCommand):
    help = 'Embed all active Question rows into ChromaDB for RAG (skips already-embedded)'

    def handle(self, *args, **options):
        api_key = os.getenv('GEMINI_API_KEY', '')
        if not api_key:
            self.stderr.write(self.style.ERROR('GEMINI_API_KEY not set in settings.py'))
            return

        genai.configure(api_key=api_key)

        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_or_create_collection(COLLECTION_NAME)

        existing_ids = set()
        if collection.count() > 0:
            existing_ids = set(collection.get()['ids'])

        questions = Question.objects.filter(is_active=True).select_related('subject', 'topic')
        total = questions.count()
        new_count = 0
        skipped = 0

        self.stdout.write(f'Found {total} active questions. {len(existing_ids)} already embedded.')

        for q in questions:
            qid = str(q.id)
            if qid in existing_ids:
                skipped += 1
                continue

            try:
                result = genai.embed_content(
                    model=EMBEDDING_MODEL,
                    content=q.text,
                    task_type="retrieval_document",
                )
                collection.add(
                    ids=[qid],
                    embeddings=[result['embedding']],
                    documents=[q.text],
                    metadatas=[{
                        'subject':        q.subject.name,
                        'topic':          q.topic.name if q.topic else '',
                        'difficulty':     q.difficulty,
                        'correct_option': q.correct_option,
                        'explanation':    q.explanation or '',
                    }]
                )
                new_count += 1
                self.stdout.write(f'  Embedded question {qid} ({q.subject.name})')
                time.sleep(0.5)  # stay under free-tier 10 RPM

            except Exception as e:
                self.stderr.write(self.style.WARNING(f'  Skipped question {qid}: {e}'))
                continue

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. Newly embedded: {new_count}. Already had: {skipped}. '
            f'Total in ChromaDB: {collection.count()}'
        ))
