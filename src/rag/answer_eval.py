"""Generate answers for the golden set, judge them, and compute faithfulness.
Every row is appended to a JSONL file the moment it exists, so a run that is cut off (rate limit,
daily quota, closed laptop) can be resumed without repeating or paying for finished work."""
import json
from collections import defaultdict
from pathlib import Path

from .judge import JUDGE_VERSION


def read_rows(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_row(path: str | Path, row: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()


def build_answer_row(entry: dict, hits: list, out: dict, model: str, prompt_version: str = "v1") -> dict:
    return {
        "id": entry["id"], "type": entry["type"], "question": entry["question"],
        "answer": out["answer"], "refused": out["refused"],
        "cited": [{"n": c["n"], "chunk_id": c["chunk_id"], "doc": c["doc"], "page": c["page"]}
                  for c in out["citations"]],
        "retrieved": [h.to_dict() for h in hits],
        "input_tokens": out["input_tokens"], "output_tokens": out["output_tokens"],
        "model": model, "prompt_version": prompt_version,
    }


def generate_answers(entries, search_fn, answer_fn, k, model, done_ids=frozenset(), on_row=None):
    """Ask every golden question through the same two calls /ask uses (search, then answer)."""
    made = []
    for e in entries:
        if e["id"] in done_ids:
            continue
        hits = search_fn(e["question"], k)
        row = build_answer_row(e, hits, answer_fn(e["question"], hits), model)
        made.append(row)
        if on_row:
            on_row(row)
    return made


def judge_rows(answer_rows, judge_fn, model, done_ids=frozenset(), on_row=None, judge_version=JUDGE_VERSION):
    """Judge every answer that is not a refusal. A refusal makes no claims, so there is nothing to check."""
    made = []
    for a in answer_rows:
        if a["refused"] or a["id"] in done_ids:
            continue
        j = judge_fn(a["question"], a["retrieved"], a["answer"])
        row = {"id": a["id"], "verdict": None if j.verdict is None else ("yes" if j.verdict else "no"),
               "reason": j.reason, "raw": j.raw, "judge_version": JUDGE_VERSION, "model": model,
               "input_tokens": j.input_tokens, "output_tokens": j.output_tokens}
        made.append(row)
        if on_row:
            on_row(row)
    return made


def finished_judgment_ids(judgments: list[dict]) -> set[str]:
    """Judgments with a clear yes/no. An unparseable one is NOT finished, so a resume tries it again."""
    return {j["id"] for j in judgments if j["verdict"] in ("yes", "no")}


def _group(answers, judgments):
    verdict_of = {j["id"]: j["verdict"] for j in judgments}   # later rows win (a retry replaces a None)
    stats = {"answers": 0, "refused": 0, "judged": 0, "faithful": 0, "unparsed": 0, "pending": 0}
    for a in answers:
        stats["answers"] += 1
        if a["refused"]:
            stats["refused"] += 1
            continue
        v = verdict_of.get(a["id"])
        if v == "yes":
            stats["judged"] += 1
            stats["faithful"] += 1
        elif v == "no":
            stats["judged"] += 1
        elif a["id"] in verdict_of:
            stats["unparsed"] += 1
        else:
            stats["pending"] += 1
    stats["faithfulness"] = round(stats["faithful"] / stats["judged"], 4) if stats["judged"] else None
    return stats


def summarize_faithfulness(answers: list[dict], judgments: list[dict]) -> dict:
    """Faithfulness = judged-faithful answers / judged answers (refusals and unparseable verdicts excluded)."""
    by_type = defaultdict(list)
    for a in answers:
        by_type[a["type"]].append(a)
    unanswerable = [a for a in answers if a["type"] == "unanswerable"]
    answerable = [a for a in answers if a["type"] != "unanswerable"]
    judge_versions = sorted({j["judge_version"] for j in judgments})
    return {
        "judge_versions": judge_versions,
        "overall": _group(answers, judgments),
        "by_type": {t: _group(rows, judgments) for t, rows in sorted(by_type.items())},
        "refusals": {
            "refused_on_unanswerable": sum(a["refused"] for a in unanswerable),
            "unanswerable_total": len(unanswerable),
            "refused_on_answerable": sum(a["refused"] for a in answerable),
            "answerable_total": len(answerable),
        },
        "tokens": {"answer_input": sum(a["input_tokens"] for a in answers),
                   "answer_output": sum(a["output_tokens"] for a in answers),
                   "judge_input": sum(j["input_tokens"] for j in judgments),
                   "judge_output": sum(j["output_tokens"] for j in judgments)},
    }