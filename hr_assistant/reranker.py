"""Local document reranking using FastEmbed."""

from functools import lru_cache
from fastembed.rerank.cross_encoder import TextCrossEncoder

from hr_assistant import config


@lru_cache(maxsize=1)
def get_reranker():
    """Initialize and reuse the local reranking model."""
    return TextCrossEncoder(
        model_name=config.RERANKER_MODEL_NAME
    )


def rerank(
    query: str,
    candidates: list,
    top_n: int = config.TOP_K_RESULTS,
) -> list:
    """Return the most relevant documents."""

    if not candidates:
        return []

    model = get_reranker()

    texts = [c.page_content for c in candidates]

    scores = list(model.rerank(query, texts))

    ranked = sorted(
        zip(scores, candidates),
        key=lambda x: x[0],
        reverse=True,
    )

    return [doc for score, doc in ranked[:top_n]]