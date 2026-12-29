"""Turn the source PDF into page-tagged text chunks for retrieval.

Each chunk carries the exact page number it came from, so the assistant
can always point back to where an answer's evidence lives.
"""
import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader

HEADER_RE = re.compile(
    r"AICTE Model Curriculum for UG Degree Course in Computer Science and "
    r"Engineering \(Artificial Intelligence and\s+Data Science \(AI&DS\)\)\s*"
)
BARE_PAGE_NUM_RE = re.compile(r"^\s*\d+\s*$", re.MULTILINE)


def clean_page_text(raw: str) -> str:
    text = HEADER_RE.sub("", raw)
    text = BARE_PAGE_NUM_RE.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def chunk_words(words: list[str], size: int, overlap: int):
    if size <= overlap:
        raise ValueError("chunk size must be greater than overlap")
    step = size - overlap
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        if not piece:
            continue
        yield " ".join(piece)
        if start + size >= len(words):
            break


def build_chunks(pdf_path: Path, chunk_size: int, overlap: int) -> list[dict]:
    reader = PdfReader(str(pdf_path))
    chunks = []
    chunk_id = 0
    for page_index, page in enumerate(reader.pages):
        page_number = page_index + 1
        text = clean_page_text(page.extract_text() or "")
        words = text.split()
        if not words:
            continue
        for piece in chunk_words(words, chunk_size, overlap):
            chunks.append(
                {
                    "id": chunk_id,
                    "page": page_number,
                    "text": piece,
                }
            )
            chunk_id += 1
    return chunks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", default="data/aicte_curriculum.pdf")
    parser.add_argument("--out", default="data/chunks.json")
    parser.add_argument("--chunk-size", type=int, default=220, help="words per chunk")
    parser.add_argument("--overlap", type=int, default=0, help="word overlap between chunks")
    args = parser.parse_args()

    chunks = build_chunks(Path(args.pdf), args.chunk_size, args.overlap)
    Path(args.out).write_text(json.dumps(chunks, indent=2), encoding="utf-8")
    print(f"Wrote {len(chunks)} chunks from {args.pdf} -> {args.out} "
          f"(chunk_size={args.chunk_size}, overlap={args.overlap})")


if __name__ == "__main__":
    main()
