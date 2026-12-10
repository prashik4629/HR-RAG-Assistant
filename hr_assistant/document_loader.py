"""Load local HR policies and noise documents."""

from pathlib import Path

from langchain_core.documents import Document

from hr_assistant import config


def extract_policy_category(text: str) -> str:
    """Extract category from document metadata."""

    for line in text.splitlines()[:5]:

        stripped = line.strip().lower()

        if stripped.startswith("policy category:"):
            return line.split(":", 1)[1].strip()

        if stripped.startswith("category:"):
            return line.split(":", 1)[1].strip()

    return "Unknown"


def load_documents_from_local() -> list[Document]:
    """Load HR policy text files from local storage."""

    data_dir = Path(config.LOCAL_DATA_DIR)
    documents = []

    for file in sorted(data_dir.glob("*.txt")):

        text = file.read_text(encoding="utf-8")

        documents.append(Document(
            page_content=text,
            metadata={
                "source": file.name,
                "policy_category": extract_policy_category(text),
                "local_path": str(file),
            },
        ))

    return documents


def load_noise_documents() -> list[Document]:
    """Load non-HR documents for retrieval testing."""

    from hr_assistant.processor import parse_local_file

    noise_dir = Path(config.LOCAL_DATA_DIR) / "noise"
    documents = []

    for file in sorted(noise_dir.iterdir()):

        if not file.is_file():
            continue

        if file.suffix.lower() not in (
            ".txt", ".pdf", ".docx", ".pptx"
        ):
            continue

        text = parse_local_file(file)

        documents.append(Document(
            page_content=text,
            metadata={
                "source": file.name,
                "policy_category": extract_policy_category(text),
                "local_path": str(file),
            },
        ))

    return documents