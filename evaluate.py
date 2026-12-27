"""Ask all 25 test questions and save every answer.

  python evaluate.py before --chunk-words 120
  python evaluate.py after  --chunk-words 300

Only the chunk size differs between runs. Marks are given by a person, in
evaluation/marks.csv; `python report.py` then does the arithmetic.
"""
import argparse
import csv
import json
from pathlib import Path

import rag

HERE = Path(__file__).parent / "evaluation"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="name for this run, such as before or after")
    parser.add_argument("--chunk-words", type=int, default=rag.CHUNK_WORDS)
    args = parser.parse_args()

    with open(HERE / "questions.csv", encoding="utf-8-sig", newline="") as file:
        questions = list(csv.DictReader(file))
    index = rag.Index(rag.load_chunks(args.chunk_words))
    rag.ask(index, "What is this document about?")  # load the model before timing

    rows, peak = [], 0
    for q in questions:
        result = rag.ask(index, q["question"])
        peak = max(peak, sum(m["size"] for m in rag.call_ollama("/api/ps")["models"]))
        read = list(dict.fromkeys(p["page"] for p in result["passages"]))
        rows.append({**q, "answer": result["answer"], "cited_pages": result["cited"],
                     "invalid_citations": result["bad_citations"], "pages_read": read,
                     "seconds": result["seconds"]})
        print(f"{q['id']:4}{result['seconds']:6}s  {result['answer'][:90]!r}", flush=True)

    run = {"name": args.name, "model": rag.MODEL, "chunk_words": args.chunk_words,
           "context_words": rag.CONTEXT_WORDS, "chunks": len(index.chunks),
           "model_memory_gb": round(peak / 1e9, 2), "rows": rows}
    path = HERE / f"run_{args.name}.json"
    path.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
