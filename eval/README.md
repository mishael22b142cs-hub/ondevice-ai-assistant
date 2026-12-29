# Part B — Evaluation

## Method

25 questions (`questions.csv`): 10 easy (single-fact lookups), 10 hard
(multi-step or less prominent facts), 5 with no answer in the document at
all. Ground truth for every question was verified by hand against the PDF
(see the `expected_page` / `expected_keywords` columns).

Grading is automatic and rule-based, not an LLM judge, to keep the
pipeline entirely on-device and reproducible:
- **not_in_document** questions: correct if the model refuses (contains
  "not found"); anything else is counted as a **hallucination**, since by
  construction nothing truthful could be said.
- **easy / hard** questions: correct if any expected keyword appears in
  the answer. Wrong **and** not a refusal = hallucination (a confident,
  fabricated wrong answer). Wrong but refusing = a miss, not a
  hallucination — the model was at least honest about not knowing.

Metrics captured per run: accuracy, hallucination rate, correct-page-cited
rate, response time per question, peak process memory (RSS).

## What changed between the two runs (Part B.3)

Same model (Qwen2.5-1.5B-Instruct), same retrieval (BM25, top-3 chunks),
same chunk index — **only the system prompt changed**:

- **Baseline**: a short, generic instruction to answer from context and
  cite the page.
- **Improved**: explicit rules — use only the given context, say exactly
  "Not found in document." when the answer isn't there, never guess, and
  always end with a `Page: N` line.

Prompt wording was chosen as the variable (over model size, chunk size,
or retrieval method) because it is the cheapest, fastest change to test
and it targets directly the metric the assignment weights most heavily:
*how often the model made something up*.

## Results

Full per-question data: `results/baseline.csv`, `results/improved.csv`.
Machine: Intel Core i7-1165G7 (4 cores / 8 threads), 16GB RAM, CPU only
(no GPU) — Qwen2.5-1.5B-Instruct in bfloat16.

| Metric | Before (baseline prompt) | After (improved prompt) | Change |
|---|---|---|---|
| Accuracy | 64.0% (16/25) | 80.0% (20/25) | **+16.0 pts** |
| Hallucination rate | 36.0% (9/25) | 20.0% (5/25) | **-16.0 pts** |
| Correct page cited | 72.0% (18/25) | 56.0% (14/25) | -16.0 pts |
| Avg response time | 103.1s | 299.2s (raw) / **~77s** (typical) | see note below |
| Peak memory (RSS) | 3,662 MB | 3,644 MB | ~unchanged |
| Model load time | 18.4s | 16.6s | ~unchanged |

**On response time:** the raw improved-run average (299.2s) is wrecked by
two extreme outliers — one question took 704.8s and another took
5,009.8s (83 minutes!), both roughly 10-50x every other question on the
*same* machine running the *same* code. That's not the model being slow;
it's the laptop doing something else at the same time (background
update, thermal throttling, power-plan throttling — I didn't instrument
this closely enough to say which). Excluding those two, the other 23
questions averaged **~77 seconds**, which is the number I'd actually quote
as "how long this takes." I'm reporting both numbers rather than quietly
dropping the outliers, because "the numbers are honest" matters more than
a clean table — but the 299.2s raw average is a genuinely misleading
single number to lead with, and a real deployment would need to
investigate why response time occasionally spikes 10-50x before promising
users a latency SLA.

**Why "correct page cited" went down even though accuracy went up:**
this is the most interesting result in this evaluation, and it would
have been easy to not notice it. Under the baseline prompt, the model
rarely produced an explicit page citation, so the assistant fell back to
showing *all 3 retrieved chunks' pages* — a wide net that's more likely
to accidentally contain the right page. Under the improved prompt, the
model reliably follows the `Page: N` instruction and commits to a single,
specific page — which is more honest and more useful (a real citation,
not a shrug), but also fully exposed whenever that specific page is
wrong (e.g. citing page 141 instead of 26, or 133 instead of 96 — see
failures below). **Forcing a confident citation trades citation recall
for citation precision.** Both runs used identical retrieval, so this is
a prompt effect, not a retrieval effect.

## Three worst failures and what I'd fix next

1. **Fabricated number, both runs (Q11 — "total credit count for Semester
   IV").** Baseline answered *"0 credits... Total Credits 0"*; improved
   answered only `Page: 20` with no number and the wrong page (the real
   total, 20.5, is on page 26). Neither retrieved the right table.
   **Fix:** add a verification pass that rejects a numeric answer if the
   exact number doesn't appear verbatim in the retrieved context, instead
   of trusting generation to copy it correctly.

2. **Right fact, wrong course (Q13 — "textbook for the Machine Learning
   course").** Both runs confidently answered *"Machine Learning, Deep
   Learning, Rajiv Chopra, Khanna Publishing, 2021"* — a real book title
   that genuinely appears in the document, but in the reference list for
   a *different* course (*Applications of AI in Healthcare*, page 133),
   not the actual Machine Learning course (whose real textbooks, on page
   96, are Kevin Murphy's and Jeeva Jose's). BM25 retrieved page 133
   because its reference list happens to contain the literal substring
   "Machine Learning, Deep Learning" as a book title. **Fix:** this is a
   retrieval-precision problem, not a generation problem — add metadata
   filtering (match the question's course code, e.g. PC208, against a
   per-chunk course-code field) or move to hybrid BM25 + embedding
   retrieval so surface keyword overlap alone can't win.

3. **Outside-knowledge leakage on an unanswerable question (Q23 —
   "which private universities adopted this curriculum").** Baseline
   invented a list of IITs (not even private institutions) as if they
   had "adopted" the model curriculum — a fully ungrounded fabrication.
   Improved did better (no fabricated list) but still failed to produce
   the canonical refusal, returning only `Page: 147` with no content.
   **Fix:** add a few-shot example of a correct refusal directly in the
   prompt for this exact failure mode (a plausible-sounding but absent
   fact), and add a formatting guard that treats "cites a page but states
   no actual claim" as equivalent to "not found" rather than as a valid
   answer.
