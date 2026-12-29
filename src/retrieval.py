"""BM25 lexical retrieval over the chunked document.

BM25 (via rank_bm25) needs no embedding model download and no GPU, so the
whole retrieval step stays fast and fully offline on a laptop CPU. It also
gives a transparent, easy-to-defend ranking (term overlap + frequency)
compared to a black-box embedding similarity score.
"""
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


class ChunkIndex:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self._corpus_tokens = [tokenize(c["text"]) for c in chunks]
        self.bm25 = BM25Okapi(self._corpus_tokens)

    @classmethod
    def from_file(cls, path: str | Path) -> "ChunkIndex":
        chunks = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(chunks)

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        results = []
        for i in ranked[:top_k]:
            chunk = self.chunks[i]
            results.append({**chunk, "score": float(scores[i])})
        return results
