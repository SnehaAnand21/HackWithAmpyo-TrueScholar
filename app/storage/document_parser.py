"""PDF / TXT / Markdown document parser using PyMuPDF for live demo uploads."""

import re
import uuid
from pathlib import Path
from typing import List

from app.schemas.common import EvidencePassageInput


def chunk_text(text: str, max_chars: int = 650, overlap_chars: int = 100) -> List[str]:
    """Split text cleanly on sentence/paragraph boundaries into evidence passages."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    chunks: List[str] = []
    current = ""
    for sent in sentences:
        if not current:
            current = sent
        elif len(current) + 1 + len(sent) <= max_chars:
            current = f"{current} {sent}"
        else:
            chunks.append(current.strip())
            tail = current[-overlap_chars:].strip() if overlap_chars > 0 else ""
            # Avoid starting mid-word
            if tail and " " in tail:
                tail = tail.split(" ", 1)[1]
            current = f"{tail} {sent}".strip() if tail else sent
    if current.strip():
        chunks.append(current.strip())
    return chunks


def parse_uploaded_file(
    filename: str,
    content: bytes,
    document_title: str | None = None,
) -> List[EvidencePassageInput]:
    """Extract page-referenced evidence passages from an uploaded PDF, TXT, or MD file."""
    doc_id = f"UP-{uuid.uuid4().hex[:8].upper()}"
    title = (document_title or Path(filename).stem).strip() or filename
    ext = Path(filename).suffix.lower()
    passages: List[EvidencePassageInput] = []

    if ext == ".pdf":
        import fitz  # PyMuPDF

        with fitz.open(stream=content, filetype="pdf") as pdf:
            for page_idx, page in enumerate(pdf, start=1):
                page_text = page.get_text("text") or ""
                for chunk_idx, chunk in enumerate(chunk_text(page_text), start=1):
                    passages.append(
                        EvidencePassageInput(
                            passage_id=f"{doc_id}-P{page_idx}-C{chunk_idx}",
                            document_id=doc_id,
                            document_title=title,
                            page_number=page_idx,
                            text=chunk,
                            credibility_score=0.9,
                        )
                    )
    elif ext in {".txt", ".md", ".csv"}:
        decoded = content.decode("utf-8", errors="replace")
        for chunk_idx, chunk in enumerate(chunk_text(decoded), start=1):
            passages.append(
                EvidencePassageInput(
                    passage_id=f"{doc_id}-P1-C{chunk_idx}",
                    document_id=doc_id,
                    document_title=title,
                    page_number=1,
                    text=chunk,
                    credibility_score=0.9,
                )
            )
    else:
        raise ValueError(
            f"Unsupported file type '{ext}'. Supported types: .pdf, .txt, .md, .csv"
        )

    return passages
