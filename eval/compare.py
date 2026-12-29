"""Builds the before/after comparison table required by Part B.4.

Usage:
    python eval/compare.py eval/results/baseline.csv eval/results/improved.csv
"""
import csv
import sys
from pathlib import Path


def summarize(path: str) -> dict:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    n = len(rows)
    correct = sum(r["correct"] == "True" for r in rows)
    halluc = sum(r["hallucinated"] == "True" for r in rows)
    page_hit = sum(r["page_hit"] == "True" for r in rows)
    avg_time = sum(float(r["response_time_sec"]) for r in rows) / n
    return {
        "n": n,
        "accuracy_pct": round(100 * correct / n, 1),
        "hallucination_pct": round(100 * halluc / n, 1),
        "page_citation_accuracy_pct": round(100 * page_hit / n, 1),
        "avg_response_time_sec": round(avg_time, 2),
    }


def main():
    before_path, after_path = sys.argv[1], sys.argv[2]
    before = summarize(before_path)
    after = summarize(after_path)

    lines = []
    lines.append("| Metric | Before (baseline prompt) | After (improved prompt) | Change |")
    lines.append("|---|---|---|---|")
    for key, label in [
        ("accuracy_pct", "Accuracy (%)"),
        ("hallucination_pct", "Hallucination rate (%)"),
        ("page_citation_accuracy_pct", "Correct page cited (%)"),
        ("avg_response_time_sec", "Avg response time (s)"),
    ]:
        b, a = before[key], after[key]
        delta = round(a - b, 2)
        sign = "+" if delta > 0 else ""
        lines.append(f"| {label} | {b} | {a} | {sign}{delta} |")

    table = "\n".join(lines)
    print(table)
    out_path = Path(before_path).parent / "comparison.md"
    out_path.write_text(
        "# Before / After: baseline prompt vs anti-hallucination prompt\n\n" + table + "\n",
        encoding="utf-8",
    )
    print(f"\nWritten to {out_path}")


if __name__ == "__main__":
    main()
