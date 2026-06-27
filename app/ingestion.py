"""
PDF/text ingestion pipeline.

Extraction: PyMuPDF (fitz) — handles complex layouts, multi-column PDFs,
  and tables far better than pypdf.

Chunking: Recursive splitter that respects natural text boundaries. It tries
  to split on paragraph breaks first, then sentence boundaries, then words —
  so a chunk is never cut in the middle of a sentence when avoidable. Each
  chunk is bounded by CHUNK_SIZE tokens 

"""
import re

import fitz 

from .config import settings


def extract_text_from_pdf(path: str) -> str:
    doc = fitz.open(path)
    pages = []
    for page in doc:
        text = page.get_text("text")
        if text.strip():
            pages.append(text)
    doc.close()
    return "\n\n".join(pages)


def extract_text(path: str) -> str:
    if path.lower().endswith(".pdf"):
        return extract_text_from_pdf(path)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _split_by(text: str, separator: str) -> list[str]:
    parts = re.split(separator, text)
    return [p.strip() for p in parts if p.strip()]


def _recursive_split(text: str, chunk_size: int, overlap: int) -> list[str]:
    """
    Splits text by trying progressively finer separators:
      1. Double newline (paragraph boundary)
      2. Single newline
      3. Sentence-ending punctuation
      4. Spaces (word boundary, last resort)

    Merges small pieces back together up to chunk_size, with an overlap
    of `overlap` characters carried forward between consecutive chunks.
    """
    separators = [r"\n\n+", r"\n", r"(?<=[.!?])\s+", r" "]

    if len(text) <= chunk_size:
        return [text]

    # Try each separator until i get reasonably sized pieces
    pieces = None
    for sep in separators:
        pieces = _split_by(text, sep)
        if len(pieces) > 1:
            break

    if not pieces or len(pieces) == 1:
        # Hard split as absolute last resort
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size - overlap)]

    chunks: list[str] = []
    current = ""

    for piece in pieces:
        candidate = (current + " " + piece).strip() if current else piece

        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
                # Carry overlap: grab the tail of current as seed for next chunk
                current = current[-overlap:].strip() + " " + piece
                current = current.strip()
            else:
                # Single piece exceeds chunk_size — recurse
                chunks.extend(_recursive_split(piece, chunk_size, overlap))
                current = ""

    if current:
        chunks.append(current)

    return [c for c in chunks if c.strip()]


def chunk_text(text: str) -> list[str]:
    # Normalize whitespace but preserve paragraph structure
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []
    return _recursive_split(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
