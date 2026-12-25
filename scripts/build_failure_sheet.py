"""Find every baseline failure and write the sheet you will label.
Writes into results/failure_analysis/:  failure_labels.csv (to fill in), unflagged_review.md (to skim).
Run:  python scripts/build_failure_sheet.py
      python scripts/build_failure_sheet.py --judgments results/baseline_judgments_v2.jsonl   (if you adopted judge_v2)
It refuses to overwrite your labels unless you pass --force."""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.answer_eval import read_rows  # noqa: E402
from rag.failures import BUCKETS, collect_failures, sheet_rows  # noqa: E402
from rag.golden import load_golden  # noqa: E402


def add_input_args(ap):
    ap.add_argument("--golden", default=str(ROOT / "data" / "golden.jsonl"))
    ap.add_argument("--retrieval", default=str(ROOT / "results" / "baseline_retrieval.json"))
    ap.add_argument("--answers", default=str(ROOT / "results" / "baseline_answers.jsonl"))
    ap.add_argument("--judgments", default=str(ROOT / "results" / "baseline_judgments.jsonl"))
    ap.add_argument("--pages", default=str(ROOT / "data" / "pages.jsonl"))


def load_failures(args):
    """Shared by the labelling script: read all the baseline result files and collect the failures."""
    entries = load_golden(args.golden)
    retrieval = {r["id"]: r for r in json.loads(Path(args.retrieval).read_text(encoding="utf-8"))["rows"]}
    answers = {a["id"]: a for a in read_rows(args.answers)}
    judgments = {}
    for j in read_rows(args.judgments):          # later rows win
        judgments[j["id"]] = j
    pages = {(p["doc"], p["page"]): p["text"] for p in read_rows(args.pages)}
    return collect_failures(entries, retrieval, answers, judgments, pages)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    add_input_args(ap)
    ap.add_argument("--dir", default=str(ROOT / "results" / "failure_analysis"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    out = Path(args.dir)
    if (out / "failure_labels.csv").exists() and not args.force:
        sys.exit(f"{out / 'failure_labels.csv'} already exists; refusing to overwrite your labels (use --force)")
    failures, unflagged = load_failures(args)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "failure_labels.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "type", "flags", "suggested", "bucket", "note"])
        writer.writeheader()
        writer.writerows(sheet_rows(failures))
    lines = ["# Answers nobody flagged (skim these)\n",
             "No retrieval miss, no refusal problem, and the judge said faithful. But faithful is not the same as "
             "correct. Compare each model answer with the reference answer and note any that are wrong.\n"]
    for u in unflagged:
        lines.append(f"\n## {u['id']} ({u['type']})\n**Q:** {u['question']}\n\n**Reference:** {u['reference_answer']}\n\n"
                     f"**Model:** {u['model_answer']}\n")
    (out / "unflagged_review.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"{len(failures)} failures to label, {len(unflagged)} unflagged answers to skim -> {out}")
    print("\nbuckets you will choose from:")
    for i, b in enumerate(BUCKETS, start=1):
        print(f"  {i}. {b.key}: {b.meaning}")