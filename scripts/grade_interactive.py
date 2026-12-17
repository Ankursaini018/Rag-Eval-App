"""Grade the sampled answers one at a time, right in the terminal. Blind: no judge verdicts are shown.
Your labels are saved into results/judge_check/my_labels.csv after EVERY answer.
Run:  python scripts/grade_interactive.py
You can type q to stop and run it again later: items you already labelled are skipped."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.answer_eval import read_rows  # noqa: E402

CHECK = ROOT / "results" / "judge_check"
VALID = {"y": "yes", "yes": "yes", "n": "no", "no": "no"}


def read_label_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{"id": r["id"], "label": (r.get("label") or "").strip(), "note": (r.get("note") or "").strip()}
                for r in csv.DictReader(f)]


def save_label_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "label", "note"])
        for r in rows:
            writer.writerow([r["id"], r["label"], r["note"]])


if __name__ == "__main__":
    labels_path = CHECK / "my_labels.csv"
    if not labels_path.exists() or not (CHECK / "sample.json").exists():
        sys.exit("run  python scripts/sample_for_grading.py  first")
    answers = {a["id"]: a for a in read_rows(ROOT / "results" / "baseline_answers.jsonl")}
    rows = read_label_rows(labels_path)
    todo = [i for i, r in enumerate(rows) if r["label"].lower() not in VALID]
    print(f"{len(rows) - len(todo)} of {len(rows)} already graded, {len(todo)} to go.\n"
          "For each answer: is EVERY claim in it supported by the passages shown?\n"
          "Only the passages count, not what you know. y = yes, n = no, q = quit and continue later.\n")

    try:
        for i in todo:
            a = answers[rows[i]["id"]]
            print("=" * 78)
            print(f"ITEM {i + 1} of {len(rows)}   ({rows[i]['id']})\n")
            print(f"QUESTION: {a['question']}\n")
            print(f"ANSWER:   {a['answer']}\n")
            print("PASSAGES THE MODEL SAW:")
            for n, h in enumerate(a["retrieved"], start=1):
                print(f"\n[{n}] (source: {h['doc']}, page {h['page']})\n{h['text']}")
            print("\n" + "-" * 78)
            while True:
                choice = input("Every claim supported?  [y]es / [n]o / [q]uit: ").strip().lower()
                if choice in VALID or choice == "q":
                    break
                print("please type y, n or q")
            if choice == "q":
                break
            rows[i]["label"] = VALID[choice]
            if VALID[choice] == "no":
                rows[i]["note"] = input("Which claim is NOT supported? (one short line): ").strip()
            save_label_rows(labels_path, rows)
            print(f"saved ({sum(r['label'] != '' for r in rows)}/{len(rows)} graded)\n")
    except (EOFError, KeyboardInterrupt):
        print("\nstopped; your labels so far are saved.")

    left = sum(r["label"].lower() not in VALID for r in rows)
    print(f"\n{len(rows) - left} of {len(rows)} graded." + ("" if left else "  All done: now commit my_labels.csv."))