# chatbot/signals.py
# Auto-embeds new Question rows into ChromaDB when saved via admin (single create).
# Bulk uploads (bulk_create) don't trigger signals — run
# `python manage.py build_embeddings` after bulk uploads.

import os
from django.db.models.signals import post_save
from django.dispatch import receiver

from exams.models import Question


@receiver(post_save, sender=Question)
def embed_new_question(sender, instance, created, **kwargs):
    if not created:
        return

    try:
        import chromadb
        import google.generativeai as genai
        from django.conf import settings

        api_key = os.getenv('GEMINI_API_KEY', '')
        if not api_key:
            return

        genai.configure(api_key=api_key)

        result = genai.embed_content(
            model='models/text-embedding-004',
            content=instance.text,
            task_type="retrieval_document",
        )
        embedding = result['embedding']

        chroma_path = os.path.join(settings.BASE_DIR, 'chroma_db')
        client = chromadb.PersistentClient(path=chroma_path)
        collection = client.get_or_create_collection('mocktest_questions')

        collection.add(
            ids=[str(instance.id)],
            embeddings=[embedding],
            documents=[instance.text],
            metadatas=[{
                'subject':        instance.subject.name,
                'topic':          instance.topic.name if instance.topic else '',
                'difficulty':     instance.difficulty,
                'correct_option': instance.correct_option,
                'explanation':    instance.explanation or '',
            }]
        )

    except Exception as e:
        print(f"RAG auto-embed error (non-fatal): {e}")
