"""Local document ingestion pipeline."""

import logging

from hr_assistant import config
from hr_assistant.document_loader import (
    load_documents_from_local,
    load_noise_documents,
)
from hr_assistant.splitter import split_into_chunks
from hr_assistant.vector_store import (
    build_vector_store,
    collection_exists,
    _qdrant_client,
)

logger = logging.getLogger(__name__)


def _ingest_documents(documents, name, force=False):
    """Process and store documents locally."""

    if not documents:
        raise RuntimeError("No documents found.")

    chunks = split_into_chunks(documents)

    if not chunks:
        raise RuntimeError("No chunks generated.")

    if force:
        client = _qdrant_client()

        if client.collection_exists(name):
            client.delete_collection(name)

    build_vector_store(
        chunks,
        hybrid=True,
        collection_name=name,
    )

    logger.info(
        "Ingested %d documents into %d chunks in '%s'.",
        len(documents),
        len(chunks),
        name,
    )


def ingest_hr_policies(force=False):
    """Build the clean HR collection."""

    name = config.QDRANT_COLLECTION_NAME

    if collection_exists(name) and not force:
        logger.info("Collection '%s' already populated.", name)
        return

    documents = load_documents_from_local()
    _ingest_documents(documents, name, force)


def ingest_noisy_corpus(force=False):
    """Build the mixed HR and noise collection."""

    name = config.QDRANT_NOISY_COLLECTION_NAME

    if collection_exists(name) and not force:
        logger.info("Collection '%s' already populated.", name)
        return

    documents = (
        load_documents_from_local()
        + load_noise_documents()
    )

    _ingest_documents(documents, name, force)


def run_ingestion(
    force=False,
    hr=True,
    noisy=True,
    upload=False,
):
    """Run the complete local ingestion pipeline."""

    logger.info("Starting local ingestion...")

    if hr:
        ingest_hr_policies(force=force)

    if noisy:
        ingest_noisy_corpus(force=force)

    logger.info("Local ingestion completed successfully.")