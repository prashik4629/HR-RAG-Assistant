"""Entry point for the local document ingestion pipeline."""

import argparse

from hr_assistant.vector_store import _qdrant_client
from hr_assistant.ingestion import run_ingestion
from hr_assistant.logging_config import configure_logging


def main():
    configure_logging()

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild existing collections",
    )

    parser.add_argument(
        "--hr-only",
        action="store_true",
        help="Only ingest the clean HR collection",
    )

    parser.add_argument(
        "--noisy-only",
        action="store_true",
        help="Only ingest the mixed HR and noise collection",
    )

    parser.add_argument(
        "--no-upload",
        action="store_true",
        help="Compatibility flag for local ingestion",
    )

    args = parser.parse_args()

    hr = not args.noisy_only
    noisy = not args.hr_only

    try:
        run_ingestion(
            force=args.force,
            hr=hr,
            noisy=noisy,
            upload=False,
        )

        print("\nIngestion complete.")

    finally:
        if _qdrant_client.cache_info().currsize:
            _qdrant_client().close()
            _qdrant_client.cache_clear()


if __name__ == "__main__":
    main()