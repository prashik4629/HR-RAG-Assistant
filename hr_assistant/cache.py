"""Local caching module for the HR assistant."""

import math
import re
import time
from functools import lru_cache
from threading import RLock

from hr_assistant import config
from hr_assistant.embeddings import get_embeddings_model


class SemanticCache:

    def __init__(self):
        self.entries = {}
        self._lock = RLock()

    def normalize(self, question: str) -> str:
        return " ".join(question.lower().split())

    def _purge_expired(self):
        """Remove expired cache entries."""

        with self._lock:
            now = time.monotonic()

            expired_keys = [
                key
                for key, (_, expires_at) in self.entries.items()
                if now >= expires_at
            ]

            for key in expired_keys:
                del self.entries[key]

    def get(self, question: str, thread_id: str):
        """Return an unexpired exact-match answer."""

        if not config.CACHE_ENABLED:
            return None

        with self._lock:
            self._purge_expired()

            key = (thread_id, self.normalize(question))
            entry = self.entries.get(key)

            if entry is None:
                return None

            return entry[0]

    def get_semantic(self, question: str, thread_id: str):
        """Find a semantically similar cached question."""

        if not config.CACHE_ENABLED:
            return None

        intent = cache_intent(question)

        if intent is None:
            return None

        with self._lock:
            exact_answer = self.get(question, thread_id)

            if exact_answer is not None:
                return exact_answer

            candidates = [
                (stored_question, entry)
                for (stored_thread, stored_question), entry
                in self.entries.items()
                if stored_thread == thread_id
                and cache_intent(stored_question) == intent
            ]

            if not candidates:
                return None

            query_vector = embed_question(question)

            best_score = config.CACHE_SIMILARITY_THRESHOLD
            best_answer = None
            best_expiry = 0.0

            for stored_question, entry in candidates:

                answer, expires_at = entry

                if time.monotonic() >= expires_at:
                    continue

                stored_vector = embed_question(stored_question)

                score = cosine_similarity(
                    query_vector,
                    stored_vector,
                )

                if score >= best_score:
                    best_score = score
                    best_answer = answer
                    best_expiry = expires_at

            if time.monotonic() >= best_expiry:
                return None

            return best_answer

    def set(self, question: str, answer: str, thread_id: str):
        """Store an answer with expiration and capacity limits."""

        if not config.CACHE_ENABLED:
            return

        if config.CACHE_MAX_ENTRIES <= 0:
            return

        with self._lock:
            self._purge_expired()

            key = (thread_id, self.normalize(question))

            # Remove existing entry before updating it
            self.entries.pop(key, None)

            # Remove oldest entries if cache is full
            while len(self.entries) >= config.CACHE_MAX_ENTRIES:
                oldest_key = next(iter(self.entries))
                del self.entries[oldest_key]

            expires_at = (
                time.monotonic() + config.CACHE_TTL_SECONDS
            )

            self.entries[key] = (answer, expires_at)

    def clear(self):
        """Remove all cached entries."""

        with self._lock:
            self.entries.clear()

    def size(self) -> int:
        """Return the number of unexpired entries."""

        with self._lock:
            self._purge_expired()
            return len(self.entries)


def cosine_similarity(vector_a, vector_b) -> float:
    """Calculate cosine similarity between two vectors."""

    if len(vector_a) != len(vector_b):
        raise ValueError("Vector dimensions must match.")

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    norm_a = math.sqrt(sum(a * a for a in vector_a))
    norm_b = math.sqrt(sum(b * b for b in vector_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


@lru_cache(maxsize=1)
def get_cache_embedding_model():
    """Reuse a single embedding model instance."""

    return get_embeddings_model()


@lru_cache(maxsize=500)
def embed_question(question: str) -> tuple[float, ...]:
    """Generate and reuse question embeddings."""

    model = get_cache_embedding_model()

    return tuple(model.embed_query(question))


def cache_intent(question: str) -> str | None:
    """Identify approved standalone questions for semantic caching."""

    question = " ".join(question.lower().split())
    question = question.rstrip("?").strip()

    patterns = (
        r"how many (?:days of )?"
        r"(?:annual paid|paid annual|annual) "
        r"leave(?:s| days)? "
        r"(?:do i get|do employees get|am i entitled to)",

        r"what is (?:my|the) "
        r"(?:annual paid|paid annual|annual) "
        r"leave entitlement",
    )

    if any(re.fullmatch(p, question) for p in patterns):
        return "annual_leave_entitlement"

    return None