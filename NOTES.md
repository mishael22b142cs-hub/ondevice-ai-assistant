# One-Page Note: Tools, Time, and Week One

## Tools used

- **Model:** Qwen2.5-1.5B-Instruct (Apache-2.0, 1.54B params), via Hugging
  Face `transformers`, CPU inference in bfloat16.
- **Retrieval:** BM25 (`rank_bm25`) over page-tagged chunks extracted with
  `pypdf`. No embedding model, no vector DB — kept deliberately simple and
  fully offline.
- **Eval harness:** custom Python script, rule-based grading (keyword /
  refusal matching), `psutil` for memory, wall-clock timing.
- **UI:** a thin `streamlit` app on top of the same pipeline, for the demo
  video.
- **Document:** official AICTE Model Curriculum for B.Tech CSE (AI & Data
  Science) — a public 157-page PDF (`aicte.gov.in`).
- **University data (Part C):** NIRF 2025 India Rankings plus public
  university disclosures (program pages, press coverage of AI research
  centers/industry partnerships). No paid data source.
- Development environment: Windows 11, Python 3.14, no GPU — Intel Core
  i7-1165G7 (4 cores / 8 threads), 16GB RAM. Chosen deliberately as the
  "worst case" laptop rather than a beefier dev machine, to keep the
  README's "runs in under 10 minutes" claim honest.

## Time spent

| Part | Activity | Approx. active time | Notes |
|---|---|---|---|
| Setup | Verifying Python 3.14/torch/transformers compatibility, picking and benchmarking the model (float32 vs bfloat16), downloading the PDF | ~40 min | |
| A | Ingestion, BM25 retrieval, prompts, CLI, Streamlit UI | ~1 hr | |
| B | Writing 25 ground-truth questions (verified against the PDF by hand), building the eval harness, running both prompt variants, failure analysis | ~1.5 hr active + **~3 hrs unattended compute** | The 50 generations (25 Qs × 2 prompts) took far longer than expected once real CPU throughput turned out to be ~2 tokens/sec; see `eval/README.md` |
| C | Researching NIRF/public data, designing the scoring rubric, scoring 25 universities | ~45 min | |
| D | Writing the pitch script and building the slide deck | ~45 min | |
| **Total** | | **~4.5 hrs active**, ~3 hrs of that running in parallel with unattended model inference | |

The CPU inference speed was the single biggest time sink and the most
useful thing I learned: a 1.5B model that benchmarks fine on a quick
single-question smoke test can still take 60-100+ seconds per question
once real RAG-length context is involved, and that number is not
obvious until you actually run the full evaluation.

## Honest tradeoffs made under time/hardware constraints

- Picked BM25 over an embedding-based retriever: no extra model download,
  no GPU dependency, and the curriculum document's vocabulary (course
  codes, exact titles) suits lexical search well. The cost: it won't
  handle heavily paraphrased questions as gracefully as embeddings would.
- Picked prompt wording (not model size or chunk size) as the "change one
  thing" variable for Part B, since it's the cheapest, fastest lever that
  directly targets hallucination rate — the metric the assignment
  weights most heavily.
- Grading in the eval harness is automatic/rule-based rather than
  human-reviewed or LLM-judged, to keep the whole evaluation
  reproducible and on-device, at the cost of being a blunter instrument
  than a human grader on borderline answers.

## What I'd build in week one with a team

1. **Swap BM25 for hybrid retrieval** (BM25 + a small local embedding
   model like `bge-small` or `gte-small`, <150M params) to fix the
   paraphrase-sensitivity gap identified in the failure analysis, while
   staying on-device.
2. **Multi-document support** — generalize `ingest.py` beyond one PDF so
   a campus can point the assistant at a whole policy/handbook library,
   not just one curriculum.
3. **A real citation-format guard** — right now the model sometimes skips
   the `Page: N` line even under the stricter prompt; add a second,
   cheap verification pass (or constrained decoding) that forces a valid
   citation every time rather than falling back to "pages retrieved."
4. **Quantize further (GGUF/int4 via llama.cpp)** to push response time
   and memory down for lower-end campus hardware, and benchmark the
   accuracy/speed tradeoff properly instead of assuming it's acceptable.
5. **Wire Part C's scoring sheet into actual outreach** — pick the top
   2-3 universities, confirm current data directly with each
   institution (not secondary aggregators), and turn the pitch script
   into an actual pilot proposal with a named department and timeline.
6. **Instrument and fix the response-time variance** — this evaluation
   saw two questions run 10-50x slower than every other question on
   identical code and hardware. Before quoting any latency number to a
   customer, I'd profile what's actually causing that (OS scheduling,
   thermal throttling, memory pressure) rather than averaging over it.
