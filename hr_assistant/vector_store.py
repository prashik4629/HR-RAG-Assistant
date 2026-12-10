"""08 · vector_store — store chunk embeddings in Qdrant Cloud and search them.

Covers retrieval, metadata filtering, and hybrid (dense + sparse) search.

DENSE - vector search
SPARSE - keyword search

Two entry points:
  - build_vector_store(chunks, ...)  — embed + upsert. Only ingestion (09) calls this.
  - load_vector_store(name)          — connect to an EXISTING collection, no
                            embedding. pipeline / evaluation use this.
"""


import uuid
from functools import lru_cache

from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient
from qdrant_client import models
from qdrant_client.models import FieldCondition, Filter, MatchAny, PayloadSchemaType

# langchain doc 
# page contetn and metadata are stored in the payload, 
# and the vector is stored in the vector field.

from hr_assistant import config
from hr_assistant.embeddings import get_embeddings_model


_ID_NAMESPACE = uuid.UUID("5b9c1a1e-8b1a-4f7d-9d5e-2b6a7c9d1e3f")  # fixed, arbitrary
_SPARSE_MODEL = "Qdrant/bm25" #keyword search

@lru_cache(maxsize=1)
def _qdrant_client() -> QdrantClient:
    """Connect to the local Qdrant database."""
    return QdrantClient(
        path=config.QDRANT_LOCAL_PATH
    )


def collection_exists(collection_name: str) -> bool:
    """True only if the collection exists AND has at least one point in it."""
    client = _qdrant_client()
    if not client.collection_exists(collection_name):
        return False
    return client.count(collection_name).count > 0


# load our vector store (Qdrant collection) for retrieval, filtering, and hybrid search


def load_vector_store(
    collection_name: str = config.QDRANT_COLLECTION_NAME,
    hybrid: bool = True,
) -> QdrantVectorStore:
    """Load an existing local Qdrant collection."""

    if not collection_exists(collection_name):
        raise RuntimeError(
            f"Collection '{collection_name}' is missing or empty."
        )

    kwargs = dict(
        client=_qdrant_client(),
        collection_name=collection_name,
        embedding=get_embeddings_model(),
    )

    if hybrid:
        kwargs["sparse_embedding"] = FastEmbedSparse(
            model_name=_SPARSE_MODEL
        )
        kwargs["retrieval_mode"] = RetrievalMode.HYBRID
    else:
        kwargs["retrieval_mode"] = RetrievalMode.DENSE

    return QdrantVectorStore(**kwargs)



def _stable_chunk_id(chunk) -> str:
    """Deterministic point ID from (source, chunk text) — the same chunk
    always maps to the same Qdrant point ID. Without this,
    QdrantVectorStore.from_documents generates a fresh random ID every call,
    so re-running `ingest.py` would INSERT duplicate copies instead of
    overwriting. With stable IDs, re-ingestion is a true upsert."""
    key = f"{chunk.metadata.get('source', '')}::{chunk.page_content}"
    return str(uuid.uuid5(_ID_NAMESPACE, key))



def build_vector_store(
    chunks,
    hybrid: bool = True,
    collection_name: str = config.QDRANT_COLLECTION_NAME,
) -> QdrantVectorStore:
    """Store document embeddings in local Qdrant."""

    create_local_collection(collection_name)

    kwargs = dict(
        client=_qdrant_client(),
        collection_name=collection_name,
        embedding=get_embeddings_model(),
    )

    if hybrid:
        kwargs["sparse_embedding"] = FastEmbedSparse(
            model_name=_SPARSE_MODEL
        )
        kwargs["retrieval_mode"] = RetrievalMode.HYBRID
    else:
        kwargs["retrieval_mode"] = RetrievalMode.DENSE

    store = QdrantVectorStore(**kwargs)

    store.add_documents(
        documents=chunks,
        ids=[_stable_chunk_id(c) for c in chunks],
    )

    return store


def get_retriever(
    vector_store: QdrantVectorStore,
    k: int = config.TOP_K_RESULTS,
    filter_categories: set[str] | list[str] | None = None,
):
    """Turn a vector store into a retriever.

    filter_categories restricts results to an allow-list of policy
    categories — pass a single-element set for one category, or
    config.HR_POLICY_CATEGORIES for the hard scope guardrail in
    hr_assistant/tools.py's guarded search tool.
    """
    search_kwargs = {"k": k}

    if filter_categories:
        search_kwargs["filter"] = Filter(
            must=[FieldCondition(key="metadata.policy_category",
                    match=MatchAny(any=list(filter_categories)))]
        )

    return vector_store.as_retriever(search_kwargs=search_kwargs)


def create_local_collection(collection_name):
    """Create a local collection for hybrid search."""

    client = _qdrant_client()

    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=384,
                distance=models.Distance.COSINE,
            ),
            sparse_vectors_config={
                "langchain-sparse": models.SparseVectorParams(
                    modifier=models.Modifier.IDF
                )
            },
        )