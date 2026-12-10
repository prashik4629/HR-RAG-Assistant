"""Parse local TXT, PDF, DOCX and PPTX documents."""

import io
from pathlib import Path

from docx import Document as DocxReader
from pptx import Presentation
from pypdf import PdfReader


def _parse_pdf(raw_bytes: bytes) -> str:
    """Extract text from PDF documents."""

    reader = PdfReader(io.BytesIO(raw_bytes))

    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def _parse_docx(raw_bytes: bytes) -> str:
    """Extract text from Word documents."""

    doc = DocxReader(io.BytesIO(raw_bytes))

    return "\n".join(
        p.text for p in doc.paragraphs
    )


def _parse_pptx(raw_bytes: bytes) -> str:
    """Extract text from PowerPoint presentations."""

    prs = Presentation(io.BytesIO(raw_bytes))
    lines = []

    for slide in prs.slides:

        if slide.shapes.title is not None:
            lines.append(slide.shapes.title.text)

        for shape in slide.shapes:

            if shape.has_text_frame and shape != slide.shapes.title:
                lines.append(shape.text_frame.text)

    return "\n".join(lines)


_PARSERS = {
    ".pdf": _parse_pdf,
    ".docx": _parse_docx,
    ".pptx": _parse_pptx,
}


def parse_local_file(file_path) -> str:
    """Read and parse a local document."""

    file = Path(file_path)

    ext = file.suffix.lower()

    if ext == ".txt":
        return file.read_text(encoding="utf-8")

    parser = _PARSERS.get(ext)

    if parser is None:
        raise ValueError(
            f"Unsupported file format: {ext}"
        )

    return parser(file.read_bytes())