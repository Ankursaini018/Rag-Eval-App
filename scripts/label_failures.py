"""Label every baseline failure with its cause, one at a time, in the terminal.
Shows the evidence (question, reference answer, where the gold page ranked, what the model saw, the answer,
the judge's reason). You pick a bucket number and write a one-line reason. Saved after EVERY item.
Run:  python scripts/label_failures.py            (type q to stop; run again to continue)
Need more text for an item?  python scripts/show_page.py <doc> <page>"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from build_failure_sheet import add_input_args, load_failures  # noqa: E402
from rag.failures import BUCKET_KEYS, BUCKETS  # noqa: E402

OUT = ROOT / "results" / "failure_analysis" / "failure_labels.csv"


def read_sheet(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save_sheet(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "type", "flags", "suggested", "bucket", "note"])
        writer.writeheader()
        writer.writerows(rows)


def show(f, number, total):
    print("=" * 78)
    print(f"FAILURE {number} of {total}   {f['id']}   type: {f['type']}   flags: {', '.join(f['flags'])}")
    print(f"suggested cause: {f['suggested']}\n")
    print(f"QUESTION:  {f['question']}")
    print(f"REFERENCE ANSWER (what a correct answer says): {f['reference_answer']}\n")
    if f["gold"]:
        ranks = ", ".join(f"{k}: {'NOT in top 10' if v is None else 'rank ' + str(v)}" for k, v in f["gold_ranks"].items())
        print(f"GOLD PAGES and where retrieval ranked them: {ranks}")
    print("TOP 5 RETRIEVED CHUNKS:")
    for i, h in enumerate(f["retrieved"], start=1):
        mark = "  <-- gold page" if (h["doc"], h["page"]) in [tuple(g) for g in f["gold"]] else ""
        print(f"  [{i}] {h['doc']} p{h['page']}  score {h['score']:.3f}{mark}")
    print(f"\nMODEL ANSWER{' (REFUSED)' if f['refused'] else ''}: {f['answer']}")
    if f["judge_verdict"]:
        print(f"JUDGE: {f['judge_verdict'].upper()}  {f['judge_reason']}")
    for key, text in f["gold_page_text"].items():
        print(f"\n--- text of gold page {key} (first 1500 characters) ---\n{text[:1500]}")
    print("\n--- text of the top 3 retrieved chunks (first 500 characters each) ---")
    for i, h in enumerate(f["retrieved"][:3], start=1):
        print(f"[{i}] {h['text'][:500]}\n")
    print("-" * 78)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    add_input_args(ap)
    args = ap.parse_args()
    if not OUT.exists():
        sys.exit("run  python scripts/build_failure_sheet.py  first")
    failures, _ = load_failures(args)
    by_id = {f["id"]: f for f in failures}
    rows = read_sheet(OUT)
    todo = [i for i, r in enumerate(rows) if r["bucket"] not in BUCKET_KEYS]
    print(f"{len(rows) - len(todo)} of {len(rows)} already labelled, {len(todo)} to go.\n\nCauses:")
    for i, b in enumerate(BUCKETS, start=1):
        print(f"  {i}. {b.key}: {b.meaning}")
    print()
    try:
        for i in todo:
            show(by_id[rows[i]["id"]], i + 1, len(rows))
            while True:
                choice = input("Cause number 1-9 (q = quit): ").strip().lower()
                if choice == "q" or (choice.isdigit() and 1 <= int(choice) <= len(BUCKETS)):
                    break
                print("please type a number from 1 to 9, or q")
            if choice == "q":
                break
            while True:
                note = input("One line: what in the evidence tells you that? ").strip()
                if len(note) >= 5:
                    break
                print("a short reason is required (it is what makes the label checkable later)")
            rows[i]["bucket"] = BUCKET_KEYS[int(choice) - 1]
            rows[i]["note"] = note
            save_sheet(OUT, rows)
            print(f"saved ({sum(r['bucket'] in BUCKET_KEYS for r in rows)}/{len(rows)})\n")
    except (EOFError, KeyboardInterrupt):
        print("\nstopped; your labels so far are saved.")
    left = sum(r["bucket"] not in BUCKET_KEYS for r in rows)
    print(f"\n{len(rows) - left} of {len(rows)} labelled." + ("" if left else "  All done."))