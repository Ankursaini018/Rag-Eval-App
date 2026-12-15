"""Answer every golden question with the current pipeline (same search + answer code as /ask).
Needs Qdrant running and the LLM configured in .env. Safe to stop and run again: finished questions are skipped.
Run:  python scripts/generate_answers.py --limit 3 --out results/tmp_answers.jsonl     (small trial first)
      python scripts/generate_answers.py --out results/baseline_answers.jsonl
Tip (free tier): set  $env:LLM_MIN_INTERVAL="25"  in PowerShell first, to stay under the tokens-per-minute limit."""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag import config  # noqa: E402
from rag.answer_eval import append_row, generate_answers, read_rows  # noqa: E402
from rag.generate import answer_question  # noqa: E402
from rag.golden import load_golden, validate_entries  # noqa: E402
from rag.search import search  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default=str(ROOT / "data" / "golden.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "results" / "baseline_answers.jsonl"))
    ap.add_argument("--limit", type=int, help="only the first N questions (for a trial run)")
    args = ap.parse_args()

    entries = load_golden(args.golden)
    problems = validate_entries(entries)
    if problems:
        sys.exit("golden set is invalid, fix it first:\n  " + "\n  ".join(problems))
    if args.limit:
        entries = entries[:args.limit]

    out = Path(args.out)
    done = {r["id"] for r in read_rows(out)}
    todo = [e for e in entries if e["id"] not in done]
    print(f"{len(done)} already done, {len(todo)} to go -> {out}")
    model = os.getenv("LLM_MODEL", "")
    count = 0

    def save(row):
        global count
        append_row(out, row)
        count += 1
        state = "refused" if row["refused"] else f"{len(row['cited'])} cited"
        print(f"  [{count}/{len(todo)}] {row['id']} ({row['type']}): {state}", flush=True)

    try:
        generate_answers(todo, search, answer_question, config.ASK_TOP_K, model, done_ids=done, on_row=save)
    except Exception as e:   # rate limit or daily quota after all retries, Qdrant down, ...
        print(f"\nSTOPPED after {count} new answers: {type(e).__name__}: {e}")
        print("Progress is saved. Wait (or fix the problem) and run the same command again.")
        sys.exit(2)
    rows = read_rows(out)
    print(f"\ndone: {len(rows)} answers in {out}; tokens used this run are in each row")