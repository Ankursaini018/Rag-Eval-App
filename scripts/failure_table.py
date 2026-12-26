"""Count the labelled failures per cause. Writes results/failure_analysis/failure_table.md and .json.
Run:  python scripts/failure_table.py"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.failures import BUCKET_KEYS, BUCKETS  # noqa: E402
from rag.golden import load_golden  # noqa: E402

DIR = ROOT / "results" / "failure_analysis"

if __name__ == "__main__":
    with (DIR / "failure_labels.csv").open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    bad = [r["id"] for r in rows if r["bucket"] not in BUCKET_KEYS]
    if bad:
        sys.exit(f"these failures are not labelled yet: {bad}")
    n_questions = len(load_golden(ROOT / "data" / "golden.jsonl"))
    counts = Counter(r["bucket"] for r in rows)
    by_type = Counter((r["bucket"], r["type"]) for r in rows)
    types = sorted({r["type"] for r in rows})

    lines = [f"{len(rows)} failures out of {n_questions} questions ({len(rows) / n_questions:.0%}).\n",
             "| Cause | Failures | Share of failures | Planned fix |", "|---|---:|---:|---|"]
    for b in sorted(BUCKETS, key=lambda b: -counts[b.key]):
        if counts[b.key]:
            lines.append(f"| {b.key} | {counts[b.key]} | {counts[b.key] / len(rows):.0%} | {b.fix} |")
    lines += ["", "By question type:", "", "| Cause | " + " | ".join(types) + " |", "|---|" + "---:|" * len(types)]
    for b in BUCKETS:
        if counts[b.key]:
            lines.append(f"| {b.key} | " + " | ".join(str(by_type[(b.key, t)]) for t in types) + " |")
    table = "\n".join(lines)
    (DIR / "failure_table.md").write_text(table + "\n", encoding="utf-8")
    (DIR / "failure_table.json").write_text(json.dumps(
        {"questions": n_questions, "failures": len(rows), "by_bucket": {k: counts[k] for k in BUCKET_KEYS},
         "by_bucket_and_type": {f"{b}|{t}": n for (b, t), n in sorted(by_type.items())},
         "ids_by_bucket": {k: [r["id"] for r in rows if r["bucket"] == k] for k in BUCKET_KEYS if counts[k]}},
        indent=2) + "\n", encoding="utf-8")
    print(table)