# On-Device AI Assistant — AICTE Curriculum QA

A fully local, offline-capable question-answering assistant over the
**AICTE Model Curriculum for B.Tech Computer Science & Engineering
(Artificial Intelligence and Data Science)** — a public 157-page PDF. No
cloud API, no API key, no data leaving your machine after the one-time
model download.

Every answer shows the exact page number(s) of the document it was
grounded in.

## What's inside

| Part | Where |
|---|---|
| A — the assistant itself | `src/` |
| B — evaluation (25 Qs, metrics, before/after) | `eval/` |
| C — scored list of 25 private universities | `university_scoring/` |
| D — pitch script for a VC/CTO demo video | `pitch/script.md` |
| This one-page note | `NOTES.md` |

## Quickstart (should take under 10 minutes, excluding the one-time ~3GB model download)

**Requirements:** Python 3.10+ (tested on 3.14), ~4GB free RAM, ~4GB free
disk for the model weights, internet access for the first run only.

```bash
# 1. Install PyTorch (CPU build — do this separately so pip doesn't try
#    to pull a multi-GB CUDA build you don't need for a 1.5B model)
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 2. Install everything else
pip install -r requirements.txt

# 3. Build the retrieval index from the included PDF (a few seconds)
python src/ingest.py

# 4. Ask it something (first run downloads the model, ~1-2 min on a normal
#    connection; after that, model load is ~20s and each answer takes
#    roughly a minute on an ordinary CPU laptop — see eval/README.md for
#    real measured numbers, no GPU required but also no GPU speedup)
python -m src.cli "What is the total number of credits for the program?"

# or talk to it interactively:
python -m src.cli --interactive
```

Every answer prints the page number(s) used, e.g.:
```
A: 163
Source page(s) used: [15]
```

## Optional web UI (for the demo video)

```bash
streamlit run src/app_streamlit.py
```

Same assistant, browser UI, shows the retrieved passages alongside the
answer — useful for a non-technical demo.

## How it works

1. **`src/ingest.py`** — extracts text per PDF page (`pypdf`), strips
   repeated headers/page numbers, and splits each page into ~220-word
   chunks. Every chunk keeps the exact page number it came from.
2. **`src/retrieval.py`** — BM25 lexical search (`rank_bm25`) over the
   chunks. No embedding model to download, no GPU, fully deterministic —
   a transparent ranking instead of a black-box similarity score.
3. **`src/llm.py`** — loads **Qwen2.5-1.5B-Instruct** (1.54B parameters,
   Apache-2.0, well under the 4B-parameter limit) via Hugging Face
   `transformers`, running in `bfloat16` on CPU (~3.6GB RAM instead of
   ~6GB in float32, with no accuracy loss).
4. **`src/rag.py`** — retrieves the top-3 chunks for a question, builds a
   prompt that instructs the model to answer only from that context, cite
   the page, or say `"Not found in document."` if the answer isn't there.
5. **`src/cli.py`** — the command-line front end.

## Running the evaluation (Part B)

```bash
python eval/eval_harness.py --prompt baseline --out eval/results/baseline.csv
python eval/eval_harness.py --prompt improved --out eval/results/improved.csv
python eval/compare.py eval/results/baseline.csv eval/results/improved.csv
```

This runs all 25 questions in `eval/questions.csv` (10 easy, 10 hard, 5
with no answer in the document) through the pipeline twice — once with a
simple prompt, once with a stricter anti-hallucination prompt — and writes
per-question results plus accuracy / hallucination rate / response time /
peak memory to `eval/results/`. See `eval/README.md` for the full writeup,
the worst failures, and what's next.

## Model choice

**Qwen2.5-1.5B-Instruct** — chosen over a smaller 0.5B model for
materially fewer hallucinations on multi-fact questions, and over
anything larger because it stays comfortably inside 4GB RAM in bfloat16,
which matters for "runs on a laptop first try." No paid API, no cloud
model, Apache-2.0 licensed.

## Measured results (Part B, full details in `eval/README.md`)

| | Accuracy | Hallucination rate | Typical response time |
|---|---|---|---|
| Baseline prompt | 64.0% | 36.0% | 103.1s |
| Improved (anti-hallucination) prompt | **80.0%** | **20.0%** | ~77s* |

\* excludes two extreme outliers (one question took 83 minutes on an
otherwise-idle run of identical code) — see `eval/README.md` for why I'm
reporting both the raw and trimmed averages rather than hiding the spike.

## Known limitations

- Response time is CPU-bound and can vary a lot: most answers take
  roughly 40-120 seconds on a 4-core laptop CPU, but we measured two
  outliers 10-50x slower than that during this evaluation, almost
  certainly from something else the OS was doing, not the model itself.
  Don't promise a latency SLA from this without investigating that first.
- BM25 is lexical: it will struggle with a question that paraphrases the
  document's wording heavily (no synonym understanding), and it can be
  fooled by surface keyword overlap into retrieving the wrong course's
  content (see the Part B failure analysis for a real example).
- The model occasionally skips the exact `Page: N` citation format even
  under the stricter prompt; the assistant falls back to showing the
  pages it actually retrieved as context in that case, so a citation is
  always shown — it just isn't always the model's own explicit claim.
  Counter-intuitively, the stricter prompt *lowered* our "correct page
  cited" metric even as accuracy rose, because it replaced a wide,
  lucky fallback (all 3 retrieved pages) with one specific — and
  sometimes wrong — page. See `eval/README.md` for the full explanation.
- Scoring in the evaluation harness is rule-based (keyword / refusal
  matching), not a human or LLM judge, to keep the whole pipeline
  on-device and reproducible.
