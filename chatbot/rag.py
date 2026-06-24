# chatbot/rag.py
# RAG (Retrieval-Augmented Generation) — semantic search over the Question table
# Powers the "quiz" and "study" intents by retrieving relevant questions
# from a local ChromaDB vector store, embedded with Gemini text-embedding-004.

import os
import chromadb
import google.generativeai as genai
from django.conf import settings

CHROMA_PATH      = os.path.join(settings.BASE_DIR, 'chroma_db')
COLLECTION_NAME  = 'mocktest_questions'
EMBEDDING_MODEL  = 'models/text-embedding-004'


def _get_collection():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection(COLLECTION_NAME)


def _embed_text(text: str, task_type: str = "retrieval_query") -> list:
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=text,
        task_type=task_type,
    )
    return result['embedding']


def retrieve_relevant_questions(query_text: str, n_results: int = 4, exclude_id=None) -> list:
    """
    Find questions semantically related to query_text.

    Returns a list of dicts:
      [{'id', 'text', 'subject', 'topic', 'difficulty',
        'correct_option', 'explanation'}, ...]

    Returns [] if ChromaDB is empty or any error occurs — RAG failure
    must never crash the chatbot.
    """
    try:
        collection = _get_collection()
        if collection.count() == 0:
            return []

        query_embedding = _embed_text(query_text, task_type="retrieval_query")

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results + 1,
        )

        relevant = []
        ids       = results.get('ids', [[]])[0]
        documents = results.get('documents', [[]])[0]
        metadatas = results.get('metadatas', [[]])[0]

        for qid, doc, meta in zip(ids, documents, metadatas):
            if exclude_id and str(qid) == str(exclude_id):
                continue
            relevant.append({
                'id':             qid,
                'text':           doc,
                'subject':        meta.get('subject', ''),
                'topic':          meta.get('topic', ''),
                'difficulty':     meta.get('difficulty', ''),
                'correct_option': meta.get('correct_option', ''),
                'explanation':    meta.get('explanation', ''),
            })
            if len(relevant) >= n_results:
                break

        return relevant

    except Exception as e:
        print(f"RAG retrieval error (non-fatal): {e}")
        return []


def build_retrieved_context(questions: list) -> str:
    """Format retrieved questions into text for the AI prompt."""
    if not questions:
        return 'No related questions found in the question bank.'

    lines = ["Retrieved questions from the question bank (most relevant first):"]
    for i, q in enumerate(questions, 1):
        line = f"{i}. [{q['subject']}"
        if q['topic']:
            line += f" / {q['topic']}"
        line += f", {q['difficulty']}] {q['text']}"
        if q['correct_option']:
            line += f" (Correct: {q['correct_option']})"
        if q['explanation']:
            line += f" Explanation: {q['explanation']}"
        lines.append(line)

    return '\n'.join(lines)
