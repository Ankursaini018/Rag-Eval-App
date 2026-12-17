"""Pick 20 answers for you to grade by hand (blind: the judge's verdicts are NOT shown).
Writes into results/judge_check/:  sample.json, to_grade.md, my_labels.csv (blank template).
Run:  python scripts/sample_for_grading.py
It refuses to overwrite your labels unless you pass --force."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.answer_eval import read_rows  # noqa: E402
from rag.judge_check import render_grading_markdown, select_sample, write_labels_template  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default=str(ROOT / "results" / "baseline_answers.jsonl"))
    ap.add_argument("--judgments", default=str(ROOT / "results" / "baseline_judgments.jsonl"))
    ap.add_argument("--dir", default=str(ROOT / "results" / "judge_check"))
    ap.add_argument("-n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--force", action="store_true", help="overwrite an existing sample and labels")
    args = ap.parse_args()

    out = Path(args.dir)
    if (out / "my_labels.csv").exists() and not args.force:
        sys.exit(f"{out / 'my_labels.csv'} already exists; refusing to overwrite your labels (use --force)")
    answers, judgments = read_rows(args.answers), read_rows(args.judgments)
    latest = {j["id"]: j for j in judgments}                 # later rows win
    ids = select_sample(answers, list(latest.values()), args.n, args.seed)

    out.mkdir(parents=True, exist_ok=True)
    (out / "sample.json").write_text(json.dumps({"seed": args.seed, "n": len(ids), "ids": ids}, indent=2) + "\n",
                                     encoding="utf-8")
    (out / "to_grade.md").write_text(render_grading_markdown(ids, answers), encoding="utf-8")
    write_labels_template(ids, out / "my_labels.csv")
    print(f"picked {len(ids)} answers -> {out}")
    print("Open to_grade.md to read, fill my_labels.csv with yes/no. Do NOT open the judgments file first.")