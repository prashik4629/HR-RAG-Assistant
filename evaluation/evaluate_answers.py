"""Evaluate HR assistant generated answers."""

import argparse
import json
import re
import time
from pathlib import Path

from hr_assistant.pipeline import build_hr_assistant, ask
from hr_assistant.vector_store import _qdrant_client


DATASET_PATH = Path("evaluation/dataset.json")
RESULTS_PATH = Path("evaluation/answer_results.json")


def normalize(text):

    text = text.lower()

    text = re.sub(r"(?<=\d),(?=\d)", "", text)

    text = re.sub(r"[*`]", "", text)

    return " ".join(text.split())


def load_results():

    if RESULTS_PATH.exists():
        return json.loads(
            RESULTS_PATH.read_text(encoding="utf-8")
        )["results"]

    return []


def save_results(results):

    total = len(results)

    summary = {
        "evaluated_questions": total,
        "keyword_match_rate": round(
            sum(r["keyword_match"] for r in results)
            / total, 4
        ) if total else 0,
        "citation_match_rate": round(
            sum(r["citation_match"] for r in results)
            / total, 4
        ) if total else 0,
        "automated_pass_rate": round(
            sum(r["automated_pass"] for r in results)
            / total, 4
        ) if total else 0,
        "average_latency_ms": round(
            sum(r["latency_ms"] for r in results)
            / total, 3
        ) if total else 0,
    }

    report = {
        "summary": summary,
        "results": results,
    }

    RESULTS_PATH.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    return summary


def evaluate_answers(batch_size=5):

    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    results = load_results()

    completed_ids = {
        item["id"] for item in results
    }

    pending = [
        item for item in dataset
        if item["id"] not in completed_ids
    ]

    if not pending:
        print("All questions already evaluated.")
        return

    agent = build_hr_assistant()

    for item in pending[:batch_size]:

        question = item["question"]

        start = time.perf_counter()

        answer = ask(
            agent,
            question,
            thread_id=f'evaluation-{item["id"]}'
        )

        latency_ms = (
            time.perf_counter() - start
        ) * 1000

        if "temporarily unavailable" in answer.lower():

            print("LLM temporarily unavailable.")
            print("Existing results have been preserved.")
            break

        normalized_answer = normalize(answer)

        keyword_match = all(
            normalize(keyword) in normalized_answer
            for keyword in item["expected_keywords"]
        )

        citation_match = (
            item["expected_source"].lower()
            in normalized_answer
        )

        result = {
            "id": item["id"],
            "category": item["category"],
            "question": question,
            "expected_answer": item["expected_answer"],
            "generated_answer": answer,
            "expected_source": item["expected_source"],
            "keyword_match": keyword_match,
            "citation_match": citation_match,
            "automated_pass": (
                keyword_match and citation_match
            ),
            "manual_review": "pending",
            "latency_ms": round(latency_ms, 3),
        }

        results.append(result)

        save_results(results)

        status = (
            "PASS" if result["automated_pass"] else "REVIEW"
        )

        print(
            f'{item["id"]}: {status} | '
            f'Latency: {latency_ms:.2f} ms'
        )

        time.sleep(2)

    summary = save_results(results)

    print("\nANSWER EVALUATION SUMMARY")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("Remaining questions:", len(dataset) - len(results))
    print("Results saved successfully.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--batch-size",
        type=int,
        default=5
    )

    args = parser.parse_args()

    if args.batch_size < 1:
        parser.error("Batch size must be positive.")

    try:
        evaluate_answers(args.batch_size)

    finally:
        if _qdrant_client.cache_info().currsize:
            _qdrant_client().close()
            _qdrant_client.cache_clear()