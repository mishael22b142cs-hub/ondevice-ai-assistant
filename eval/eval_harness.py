"""Runs the 25 test questions through the RAG pipeline and scores them.

Usage (from project root):
    python eval/eval_harness.py --prompt baseline  --out eval/results/baseline.csv
    python eval/eval_harness.py --prompt improved  --out eval/results/improved.csv

Each invocation is its own process so the memory figure reflects one
clean run (model load + 25 questions), not a shared/warmed-up process.

Grading rule (automatic, no paid judge model -- keeps the whole
pipeline on-device):
  - "not_in_document" questions: correct if the model refuses
    (contains "not found"); any other answer counts as a hallucination,
    since by construction nothing truthful could be said.
  - "easy"/"hard" questions: correct if any of the pipe-separated
    expected keywords appears in the answer (case-insensitive). If it's
    wrong AND not a refusal, that's a hallucination (a fabricated,
    confident wrong answer) rather than an honest "I don't know".
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag import PROMPT_BASELINE, PROMPT_IMPROVED, answer_question  # noqa: E402
from src.retrieval import ChunkIndex  # noqa: E402

PROMPTS = {"baseline": PROMPT_BASELINE, "improved": PROMPT_IMPROVED}


def is_refusal(text: str) -> bool:
    return "not found" in text.lower()


def grade(category: str, expected_keywords: str, raw_answer: str):
    refusal = is_refusal(raw_answer)
    if category == "not_in_document":
        correct = refusal
        hallucinated = not refusal
        return correct, hallucinated
    keywords = [k.strip().lower() for k in expected_keywords.split("|")]
    matched = any(k in raw_answer.lower() for k in keywords)
    hallucinated = (not matched) and (not refusal)
    return matched, hallucinated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", default="eval/questions.csv")
    parser.add_argument("--chunks", default="data/chunks.json")
    parser.add_argument("--prompt", choices=PROMPTS.keys(), default="improved")
    parser.add_argument("--out", default="eval/results/run.csv")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--start", type=int, default=1, help="1-based question id to start at")
    parser.add_argument("--end", type=int, default=None, help="1-based question id to stop at (inclusive)")
    args = parser.parse_args()

    out_path = Path(args.out)
    existing = []
    if out_path.exists():
        existing = list(csv.DictReader(open(out_path, encoding="utf-8")))
    done_ids = {r["id"] for r in existing}

    system_prompt = PROMPTS[args.prompt]
    all_rows = list(csv.DictReader(open(args.questions, encoding="utf-8")))
    end = args.end or len(all_rows)
    rows = [r for r in all_rows if args.start <= int(r["id"]) <= end and r["id"] not in done_ids]

    if not rows:
        print("Nothing to do for this id range (already in --out, or empty range).")
        return

    proc = psutil.Process()
    peak_rss_mb = proc.memory_info().rss / 1e6

    t_load0 = time.time()
    index = ChunkIndex.from_file(args.chunks)
    from src.llm import load_model
    load_model()  # force model load now so it's not counted inside Q1's time
    load_time = time.time() - t_load0
    peak_rss_mb = max(peak_rss_mb, proc.memory_info().rss / 1e6)

    results = []
    for row in rows:
        t0 = time.time()
        result = answer_question(index, row["question"], system_prompt=system_prompt, top_k=args.top_k)
        elapsed = time.time() - t0
        peak_rss_mb = max(peak_rss_mb, proc.memory_info().rss / 1e6)

        correct, hallucinated = grade(row["category"], row["expected_keywords"], result.answer_text)
        cited = result.cited_pages or result.retrieved_pages
        expected_page = row["expected_page"].strip()
        page_hit = (expected_page == "") or (expected_page.isdigit() and int(expected_page) in cited)

        results.append({
            "id": row["id"],
            "category": row["category"],
            "question": row["question"],
            "answer": result.answer_text.replace("\n", " "),
            "expected_keywords": row["expected_keywords"],
            "expected_page": expected_page,
            "cited_pages": ";".join(str(p) for p in cited),
            "correct": correct,
            "hallucinated": hallucinated,
            "page_hit": page_hit,
            "response_time_sec": round(elapsed, 2),
        })
        print(f"[{row['id']:>2}/{len(all_rows)}] {row['category']:<16} "
              f"correct={correct} halluc={hallucinated} t={elapsed:.1f}s")

    combined = existing + [{**r, "correct": str(r["correct"]), "hallucinated": str(r["hallucinated"]),
                             "page_hit": str(r["page_hit"])} for r in results]
    combined.sort(key=lambda r: int(r["id"]))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(combined[0].keys()))
        writer.writeheader()
        writer.writerows(combined)

    if len(combined) < len(all_rows):
        print(f"\nBatch done: {len(combined)}/{len(all_rows)} questions answered so far in {args.out}.")
        print("Run again with --start pointing past this batch to continue.")
        return

    def as_bool(v):
        return v == "True" if isinstance(v, str) else v

    n = len(combined)
    accuracy = sum(as_bool(r["correct"]) for r in combined) / n
    halluc_rate = sum(as_bool(r["hallucinated"]) for r in combined) / n
    avg_time = sum(float(r["response_time_sec"]) for r in combined) / n

    print("\n=== Summary (all questions) ===")
    print(f"Prompt variant : {args.prompt}")
    print(f"Model load time: {load_time:.1f}s")
    print(f"Accuracy       : {accuracy*100:.1f}% ({sum(as_bool(r['correct']) for r in combined)}/{n})")
    print(f"Hallucination  : {halluc_rate*100:.1f}% ({sum(as_bool(r['hallucinated']) for r in combined)}/{n})")
    print(f"Avg resp. time : {avg_time:.2f}s")
    print(f"Peak RSS       : {peak_rss_mb:.0f} MB")
    print(f"Results written to {args.out}")

    summary_path = Path(args.out).with_suffix(".summary.txt")
    summary_path.write_text(
        f"prompt={args.prompt}\n"
        f"accuracy={accuracy*100:.1f}\n"
        f"hallucination_rate={halluc_rate*100:.1f}\n"
        f"avg_response_time_sec={avg_time:.2f}\n"
        f"peak_rss_mb={peak_rss_mb:.0f}\n"
        f"model_load_time_sec={load_time:.1f}\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
