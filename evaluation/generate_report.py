"""Generate the final HR RAG evaluation report."""

import json
from datetime import datetime, timezone
from pathlib import Path


def generate_report():

    directory = Path("evaluation")

    retrieval = json.loads(
        (directory / "retrieval_results.json")
        .read_text(encoding="utf-8")
    )

    answers = json.loads(
        (directory / "answer_results.json")
        .read_text(encoding="utf-8")
    )

    dataset = json.loads(
        (directory / "dataset.json")
        .read_text(encoding="utf-8")
    )

    results = answers["results"]

    passed = sum(
        r["manual_review"] == "passed"
        for r in results
    )

    failed = sum(
        r["manual_review"] == "failed"
        for r in results
    )

    reviewed = passed + failed

    accuracy = (
        round(passed / reviewed * 100, 2)
        if reviewed else 0
    )

    false_negatives = [
        r["id"] for r in results
        if not r["automated_pass"]
        and r["manual_review"] == "passed"
    ]

    false_positives = [
        r["id"] for r in results
        if r["automated_pass"]
        and r["manual_review"] == "failed"
    ]

    report = {
        "project": "HR RAG Assistant",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "dataset": {
            "total_questions": len(dataset),
            "total_categories": len({
                r["category"] for r in dataset
            }),
            "source_documents": len({
                r["expected_source"] for r in dataset
            }),
        },

        "retrieval_metrics": retrieval["summary"],

        "answer_metrics": answers["summary"],

        "manual_evaluation": {
            "reviewed_answers": reviewed,
            "correct_answers": passed,
            "incorrect_answers": failed,
            "factual_accuracy_percent": accuracy,
            "pending_reviews": len(results) - reviewed,
        },

        "evaluation_limitations": {
            "false_negatives": false_negatives,
            "false_positives": false_positives,
            "unsupported_claims": [
                {
                    "id": r["id"],
                    "question": r["question"],
                    "notes": r.get("review_notes", "")
                }
                for r in results
                if r["manual_review"] == "failed"
            ],
            "notes": [
                "Evaluation uses the clean HR policy collection.",
                "Keyword matching does not guarantee factual correctness.",
                "Citation matching verifies filenames, not line numbers.",
                "Some generated citation numbering is unverified.",
                "Noisy-corpus and unsupported-question evaluations remain pending.",
                "Results apply only to the selected benchmark questions."
            ]
        }
    }

    output_path = directory / "final_report.json"

    output_path.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("FINAL HR RAG EVALUATION REPORT")

    print(json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ))

    print("\nReport saved:", output_path)
    print("Additional LLM calls: 0")


if __name__ == "__main__":
    generate_report()