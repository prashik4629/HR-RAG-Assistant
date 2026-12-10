"""Evaluate HR policy document retrieval performance."""

import json
import time
from pathlib import Path

from hr_assistant import config
from hr_assistant.vector_store import (
    load_vector_store,
    get_retriever,
    _qdrant_client,
)
from hr_assistant.reranker import rerank


def evaluate_retrieval():

    dataset_path = Path("evaluation/dataset.json")

    dataset = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    store = load_vector_store(
        config.QDRANT_COLLECTION_NAME
    )

    retriever = get_retriever(
        store,
        k=config.RERANK_CANDIDATE_K
    )

    results = []

    for item in dataset:

        question = item["question"]
        expected_source = item["expected_source"]

        start_time = time.perf_counter()

        candidates = retriever.invoke(question)

        documents = rerank(
            question,
            candidates,
            top_n=config.TOP_K_RESULTS
        )

        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        sources = [
            doc.metadata.get("source")
            for doc in documents
        ]

        rank = (
            sources.index(expected_source) + 1
            if expected_source in sources
            else None
        )

        result = {
            "id": item["id"],
            "category": item["category"],
            "question": question,
            "expected_source": expected_source,
            "retrieved_sources": sources,
            "hit_at_1": rank == 1,
            "hit_at_3": rank is not None and rank <= 3,
            "hit_at_5": rank is not None and rank <= 5,
            "first_relevant_rank": rank,
            "reciprocal_rank": 1 / rank if rank else 0,
            "latency_ms": round(duration_ms, 3),
        }

        results.append(result)

        status = "PASS" if result["hit_at_5"] else "FAIL"

        print(
            f'{item["id"]}: {status} | Rank: {rank}'
        )

    total = len(results)

    if not total:
        raise ValueError("Evaluation dataset is empty.")

    summary = {
        "total_questions": total,
        "hit_at_1": round(
            sum(r["hit_at_1"] for r in results) / total, 4
        ),
        "hit_at_3": round(
            sum(r["hit_at_3"] for r in results) / total, 4
        ),
        "hit_at_5": round(
            sum(r["hit_at_5"] for r in results) / total, 4
        ),
        "mrr_at_5": round(
            sum(r["reciprocal_rank"] for r in results) / total, 4
        ),
        "average_latency_ms": round(
            sum(r["latency_ms"] for r in results) / total, 3
        ),
    }

    report = {
        "summary": summary,
        "results": results,
    }

    Path("evaluation/retrieval_results.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nRETRIEVAL EVALUATION SUMMARY")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nResults saved successfully.")


if __name__ == "__main__":

    try:
        evaluate_retrieval()

    finally:
        if _qdrant_client.cache_info().currsize:
            _qdrant_client().close()
            _qdrant_client.cache_clear()