"""Generate embeddings locally using FastEmbed."""

from langchain_community.embeddings import FastEmbedEmbeddings
from hr_assistant import config


def get_embeddings_model():
    """Return a local embedding model."""
    return FastEmbedEmbeddings(
        model_name=config.EMBEDDING_MODEL_NAME,
    )