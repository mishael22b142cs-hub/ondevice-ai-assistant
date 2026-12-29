"""Command-line QA assistant over the local chunk index.

Usage:
    python -m src.cli "What is the total credit count for the program?"
    python -m src.cli --interactive
"""
import argparse

from .rag import PROMPT_IMPROVED, answer_question
from .retrieval import ChunkIndex


def print_answer(index: ChunkIndex, question: str):
    result = answer_question(index, question, system_prompt=PROMPT_IMPROVED)
    print(f"\nQ: {result.question}")
    print(f"A: {result.answer_text}")
    print(f"Source page(s) used: {result.cited_pages or result.retrieved_pages}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", help="question to ask")
    parser.add_argument("--chunks", default="data/chunks.json")
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()

    print("Loading index and model (first run downloads/loads the model, ~1-2 min)...")
    index = ChunkIndex.from_file(args.chunks)

    if args.interactive or not args.question:
        print("Interactive mode. Type a question, or 'quit' to exit.")
        while True:
            q = input("\n> ").strip()
            if q.lower() in {"quit", "exit"}:
                break
            if q:
                print_answer(index, q)
    else:
        print_answer(index, args.question)


if __name__ == "__main__":
    main()
