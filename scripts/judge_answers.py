"""Judge whether each answer is faithful to its passages, then print/write the faithfulness score.
Safe to stop and run again: finished judgments are skipped.
Run:  python scripts/judge_answers.py --limit 3 --out results/tmp_judgments.jsonl      (small trial first)
      python scripts/judge_answers.py --answers results/baseline_answers.jsonl \
          --out results/baseline_judgments.jsonl --summary results/baseline_faithfulness.json
      python scripts/judge_answers.py --judge-version judge_v2 --only-sample results/judge_check/sample.json \
          --out results/judge_check/judgments_v2_sample.jsonl        (re-judge just the 20 graded answers)"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.answer_eval import (append_row, finished_judgment_ids, judge_rows, read_rows,  # noqa: E402
                             summarize_faithfulness)
from rag.judge import JUDGE_PROMPTS, JUDGE_VERSION, judge_answer  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default=str(ROOT / "results" / "baseline_answers.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "results" / "baseline_judgments.jsonl"))
    ap.add_argument("--summary", help="also save the numbers as JSON, e.g. results/baseline_faithfulness.json")
    ap.add_argument("--limit", type=int, help="only judge the first N non-refused answers (trial run)")
    ap.add_argument("--judge-version", default=JUDGE_VERSION, choices=sorted(JUDGE_PROMPTS))
    ap.add_argument("--only-sample", help="only judge the ids listed in this sample.json")
    args = ap.parse_args()

    answers = read_rows(args.answers)
    if not answers:
        sys.exit(f"no answers found in {args.answers}; run scripts/generate_answers.py first")
    out = Path(args.out)
    done = finished_judgment_ids(read_rows(out))
    todo = [a for a in answers if not a["refused"] and a["id"] not in done]
    if args.only_sample:
        wanted = set(json.loads(Path(args.only_sample).read_text(encoding="utf-8"))["ids"])
        todo = [a for a in todo if a["id"] in wanted]
    if args.limit:
        todo = todo[:args.limit]
    print(f"judge {args.judge_version}: {len(done)} already judged, {len(todo)} to go -> {out}")
    model = os.getenv("LLM_MODEL", "")
    count = 0

    def save(row):
        global count
        append_row(out, row)
        count += 1
        print(f"  [{count}/{len(todo)}] {row['id']}: {row['verdict']}  {row['reason'][:90]}", flush=True)

    try:
        judge_rows(todo, lambda q, r, a: judge_answer(q, r, a, version=args.judge_version), model,
                   on_row=save, judge_version=args.judge_version)
    except Exception as e:
        print(f"\nSTOPPED after {count} new judgments: {type(e).__name__}: {e}")
        print("Progress is saved. Wait (or fix the problem) and run the same command again.")
        sys.exit(2)

    if args.only_sample:
        print("\ndone. Now run: python scripts/judge_agreement.py --judgments", out)
        sys.exit(0)

    # later rows win, so a re-judged (previously unparseable) answer replaces its old row
    latest = {}
    for j in read_rows(out):
        latest[j["id"]] = j
    summary = summarize_faithfulness(answers, list(latest.values()))
    o = summary["overall"]
    print(f"\nfaithfulness: {o['faithful']}/{o['judged']} = {o['faithfulness']}   "
          f"(refused: {o['refused']}, unparseable: {o['unparsed']}, not judged yet: {o['pending']})")
    if args.summary:
        Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"saved {args.summary}")