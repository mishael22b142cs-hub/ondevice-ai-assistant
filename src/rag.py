"""Retrieval-augmented answering with two selectable prompt strategies.

PROMPT_BASELINE and PROMPT_IMPROVED are the "before" and "after" for the
Part B experiment: same model, same retrieval, same chunks -- only the
system prompt's anti-hallucination wording changes. See eval/README.md
for why this was the variable chosen to test.
"""
import re
from dataclasses import dataclass

from .llm import generate
from .retrieval import ChunkIndex

PROMPT_BASELINE = (
    "You are a helpful assistant answering questions about a curriculum "
    "document. Answer the question using the context below. Cite the "
    "page number(s) you used."
)

PROMPT_IMPROVED = (
    "You are a precise assistant answering questions ONLY from the "
    "context passages below, taken from a curriculum document. Rules:\n"
    "1. Use ONLY the given context. Never use outside knowledge.\n"
    "2. If the answer is not clearly contained in the context, respond "
    "exactly: 'Not found in document.' Do not guess or infer.\n"
    "3. If you do answer, end your reply with a line exactly formatted "
    "as: Page: <page number(s)>\n"
    "4. Keep the answer short and factual."
)

PAGE_LINE_RE = re.compile(r"Page:\s*([0-9,\s]+)", re.IGNORECASE)
INLINE_PAGE_RE = re.compile(r"\(?Page[s]?\.?\s*([0-9]+)\)?", re.IGNORECASE)


@dataclass
class RagAnswer:
    question: str
    answer_text: str
    cited_pages: list[int]
    retrieved_pages: list[int]
    retrieved_chunks: list[dict]


def _build_context(chunks: list[dict]) -> str:
    parts = []
    for c in chunks:
        parts.append(f"[Page {c['page']}] {c['text']}")
    return "\n\n".join(parts)


def _extract_pages(text: str) -> list[int]:
    m = PAGE_LINE_RE.search(text)
    if not m:
        return []
    nums = re.findall(r"\d+", m.group(1))
    seen = []
    for n in nums:
        v = int(n)
        if v not in seen:
            seen.append(v)
    return seen


def answer_question(
    index: ChunkIndex,
    question: str,
    system_prompt: str = PROMPT_IMPROVED,
    top_k: int = 3,
) -> RagAnswer:
    retrieved = index.search(question, top_k=top_k)
    context = _build_context(retrieved)
    user_prompt = f"Context:\n{context}\n\nQuestion: {question}"
    raw = generate(system_prompt, user_prompt)
    cited = _extract_pages(raw)
    return RagAnswer(
        question=question,
        answer_text=raw,
        cited_pages=cited,
        retrieved_pages=[c["page"] for c in retrieved],
        retrieved_chunks=retrieved,
    )
