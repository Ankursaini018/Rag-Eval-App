"""Check the judge against a human: pick answers to grade by hand, then measure how often the judge agrees.

The grading sheet is BLIND: it does not show the judge's verdict, so the judge cannot influence your labels.
"""
import csv
import random
from pathlib import Path

LABELS = {"yes": "yes", "y": "yes", "no": "no", "n": "no"}


def select_sample(answers: list[dict], judgments: list[dict], n: int = 20, seed: int = 13) -> list[str]:
    """Pick n answer ids to grade. Half (at most) come from answers the judge failed (NO) and the rest from
    ones it passed (YES): a sample of only YES would hide the judge being too lenient, and one of only NO
    would hide it being too strict. The random choice is seeded, so everyone gets the same sample."""
    verdict = {j["id"]: j["verdict"] for j in judgments if j["verdict"] in ("yes", "no")}
    pool = sorted(a["id"] for a in answers if not a["refused"] and a["id"] in verdict)
    if len(pool) < n:
        raise ValueError(f"only {len(pool)} judged answers available, need {n}")
    rng = random.Random(seed)
    no_ids = [i for i in pool if verdict[i] == "no"]
    yes_ids = [i for i in pool if verdict[i] == "yes"]
    n_no = min(len(no_ids), n // 2)
    n_yes = min(len(yes_ids), n - n_no)
    n_no = n - n_yes                                   # if there are few YES, take more NO
    chosen = rng.sample(no_ids, n_no) + rng.sample(yes_ids, n_yes)
    rng.shuffle(chosen)                                # order must not reveal the verdict
    return chosen


def render_grading_markdown(ids: list[str], answers: list[dict]) -> str:
    by_id = {a["id"]: a for a in answers}
    out = ["# Grade these answers (blind)\n",
           "For each item decide: is **every claim in the answer supported by the passages shown**?\n",
           "- **yes** = every claim is supported. **no** = at least one claim is missing from, or contradicts, the passages.",
           "- Only the passages count, not what you know. Ignore style, length and whether the answer is complete.",
           "- Write your label in `my_labels.csv` (column `label`: yes or no), and a short `note` for every `no`.\n"]
    for k, qid in enumerate(ids, start=1):
        a = by_id[qid]
        out.append(f"\n---\n\n## Item {k} of {len(ids)}  (id: {qid})\n")
        out.append(f"**Question:** {a['question']}\n")
        out.append(f"**Answer:** {a['answer']}\n")
        out.append("**Passages the model saw:**\n")
        for i, h in enumerate(a["retrieved"], start=1):
            out.append(f"[{i}] (source: {h['doc']}, page {h['page']})\n{h['text']}\n")
    return "\n".join(out)


def write_labels_template(ids: list[str], path: str | Path) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "label", "note"])
        for qid in ids:
            writer.writerow([qid, "", ""])


def load_labels(path: str | Path, expected_ids: list[str] | None = None) -> dict[str, dict]:
    labels = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as f:      # utf-8-sig: Excel adds a hidden marker
        for row in csv.DictReader(f):
            raw = (row.get("label") or "").strip().lower()
            if raw not in LABELS:
                raise ValueError(f"{row.get('id')}: label must be yes or no, found '{row.get('label')}'")
            labels[row["id"].strip()] = {"label": LABELS[raw], "note": (row.get("note") or "").strip()}
    if expected_ids is not None:
        missing = [i for i in expected_ids if i not in labels]
        extra = [i for i in labels if i not in expected_ids]
        if missing or extra:
            raise ValueError(f"labels do not match the sample. missing: {missing} unexpected: {extra}")
    return labels


def compute_agreement(labels: dict[str, dict], judgments: list[dict], answers: list[dict]) -> dict:
    """Compare my label with the judge's verdict on the same answers."""
    judge = {j["id"]: j for j in judgments if j["verdict"] in ("yes", "no")}   # later rows win
    by_id = {a["id"]: a for a in answers}
    matrix = {"judge_yes_me_yes": 0, "judge_yes_me_no": 0, "judge_no_me_yes": 0, "judge_no_me_no": 0}
    disagreements = []
    for qid, mine in labels.items():
        if qid not in judge:
            raise ValueError(f"{qid}: the judge has no verdict for this answer")
        j = judge[qid]
        matrix[f"judge_{j['verdict']}_me_{mine['label']}"] += 1
        if j["verdict"] != mine["label"]:
            disagreements.append({
                "id": qid, "question": by_id[qid]["question"], "answer": by_id[qid]["answer"],
                "judge": j["verdict"], "judge_reason": j["reason"], "me": mine["label"], "my_note": mine["note"],
                "kind": "judge too lenient" if j["verdict"] == "yes" else "judge too strict",
            })
    n = len(labels)
    agree = matrix["judge_yes_me_yes"] + matrix["judge_no_me_no"]
    versions = sorted({j["judge_version"] for j in judge.values()})
    return {"n": n, "agree": agree, "agreement": round(agree / n, 4) if n else None, "matrix": matrix,
            "judge_too_lenient": matrix["judge_yes_me_no"], "judge_too_strict": matrix["judge_no_me_yes"],
            "judge_versions": versions, "disagreements": disagreements}