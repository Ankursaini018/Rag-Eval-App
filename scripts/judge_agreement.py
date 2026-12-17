"""How often does the judge agree with your hand labels?
Run:  python scripts/judge_agreement.py
      python scripts/judge_agreement.py --judgments results/judge_check/judgments_v2_sample.jsonl \
          --out results/judge_check/agreement_v2.json"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag.answer_eval import read_rows  # noqa: E402
from rag.judge_check import compute_agreement, load_labels  # noqa: E402

if __name__ == "__main__":
    d = ROOT / "results" / "judge_check"
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", default=str(ROOT / "results" / "baseline_answers.jsonl"))
    ap.add_argument("--judgments", default=str(ROOT / "results" / "baseline_judgments.jsonl"))
    ap.add_argument("--labels", default=str(d / "my_labels.csv"))
    ap.add_argument("--sample", default=str(d / "sample.json"))
    ap.add_argument("--out", help="save the result as JSON, e.g. results/judge_check/agreement_v1.json")
    args = ap.parse_args()

    ids = json.loads(Path(args.sample).read_text(encoding="utf-8"))["ids"]
    try:
        labels = load_labels(args.labels, ids)
    except ValueError as e:
        sys.exit(f"problem in your labels: {e}")
    latest = {}
    for j in read_rows(args.judgments):
        latest[j["id"]] = j
    result = compute_agreement(labels, list(latest.values()), read_rows(args.answers))

    m = result["matrix"]
    print(f"judge {', '.join(result['judge_versions'])}: agrees with you on {result['agree']}/{result['n']} "
          f"= {result['agreement']:.0%}\n")
    print("                 me: yes   me: no")
    print(f"  judge: yes     {m['judge_yes_me_yes']:6d}   {m['judge_yes_me_no']:6d}    (right cell = judge too lenient)")
    print(f"  judge: no      {m['judge_no_me_yes']:6d}   {m['judge_no_me_no']:6d}    (left cell = judge too strict)")
    for d_ in result["disagreements"]:
        print(f"\n{d_['id']} [{d_['kind']}] judge={d_['judge']} me={d_['me']}\n  Q: {d_['question']}\n"
              f"  judge said: {d_['judge_reason']}\n  my note: {d_['my_note']}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"\nsaved {args.out}")