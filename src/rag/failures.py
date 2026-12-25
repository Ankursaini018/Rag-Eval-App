"""Failure analysis: find every question the baseline got wrong and sort the failures into causes (buckets).

A question is a FAILURE if any of these is true:
  retrieval_miss : an answerable question whose gold page(s) are not all in the top 5 chunks
  unfaithful     : the judge said the answer is not supported by its passages
  over_refusal   : an answerable question the app refused to answer
  no_refusal     : an unanswerable question the app answered anyway
The flags are found by code. The CAUSE (bucket) is decided by you, after looking at the evidence.
"""
from dataclasses import dataclass

TOP_K = 5


@dataclass(frozen=True)
class Bucket:
    key: str
    meaning: str
    fix: str


# One primary cause per failure. The order is the menu order (1-9) in scripts/label_failures.py.
BUCKETS = [
    Bucket("retrieval_miss", "A gold page is not in the top 10 retrieved chunks at all.",
           "Days 16-19: BM25, hybrid search, query rewriting"),
    Bucket("ranking_low", "A gold page was retrieved, but only at rank 6-10 (outside the top 5).",
           "Day 18: reranker (or a larger k)"),
    Bucket("chunking", "The gold page was retrieved but the needed text is cut across chunks, or buried in a chunk that is too big.",
           "Day 15: chunk size"),
    Bucket("parsing", "The page text is missing or garbled (for example a {* code include *} placeholder with no code).",
           "Not in the plan: re-parse the documents (needs its own day)"),
    Bucket("unfaithful_generation", "The passages were fine, but the model added claims they do not support.",
           "Days 20 and 25: prompt changes"),
    Bucket("incomplete_or_wrong_answer", "The right text was in the passages and the answer is faithful, but wrong or incomplete.",
           "Prompt or model changes (not a planned day)"),
    Bucket("refusal_error", "The app refused an answerable question, or answered an unanswerable one.",
           "Day 20: refusal fix"),
    Bucket("bad_question_or_gold", "The golden question, answer or page is wrong or ambiguous.",
           "Fix the golden entry in its own 'fix:' commit"),
    Bucket("judge_error", "The judge was wrong: the answer really is supported.",
           "Day 13 judge fix"),
]
BUCKET_KEYS = [b.key for b in BUCKETS]


def _first_rank(retrieved: list, page: tuple) -> int | None:
    for position, p in enumerate(retrieved, start=1):
        if tuple(p) == page:
            return position
    return None


def collect_failures(entries: list[dict], retrieval_rows: dict[str, dict], answers: dict[str, dict],
                     judgments: dict[str, dict], pages: dict[tuple, str] | None = None) -> tuple[list[dict], list[dict]]:
    """Return (failures, unflagged). `unflagged` are answerable, non-refused answers nobody flagged: they are
    reviewed by eye because the judge only checks faithfulness, not correctness."""
    pages = pages or {}
    failures, unflagged = [], []
    for e in entries:
        a = answers.get(e["id"])
        if a is None:
            continue
        answerable = e["type"] != "unanswerable"
        gold = [(g["doc"], g["page"]) for g in e["gold"]]
        flags, suggested, ranks, missing = [], None, {}, []
        if answerable:
            row = retrieval_rows.get(e["id"])
            retrieved = [tuple(p) for p in row["retrieved"]] if row else []
            ranks = {f"{d} p{p}": _first_rank(retrieved, (d, p)) for d, p in gold}
            missing = [g for g in gold if _first_rank(retrieved[:TOP_K], g) is None]
            if missing:
                flags.append("retrieval_miss")
                absent = [g for g in missing if _first_rank(retrieved, g) is None]
                suggested = "retrieval_miss" if absent else "ranking_low"
            if a["refused"]:
                flags.append("over_refusal")
                suggested = suggested or "refusal_error"      # if the page was never retrieved, refusing was right
        elif not a["refused"]:
            flags.append("no_refusal")
            suggested = "refusal_error"
        verdict = judgments.get(e["id"], {})
        if not a["refused"] and verdict.get("verdict") == "no":
            flags.append("unfaithful")
            suggested = suggested or "unfaithful_generation"

        if not flags:
            if answerable and not a["refused"]:
                unflagged.append({"id": e["id"], "type": e["type"], "question": e["question"],
                                  "reference_answer": e["answer"], "model_answer": a["answer"]})
            continue
        failures.append({
            "id": e["id"], "type": e["type"], "question": e["question"], "reference_answer": e["answer"],
            "gold": gold, "gold_ranks": ranks, "missing_from_top5": [f"{d} p{p}" for d, p in missing],
            "flags": flags, "suggested": suggested,
            "answer": a["answer"], "refused": a["refused"],
            "judge_verdict": verdict.get("verdict"), "judge_reason": verdict.get("reason", ""),
            "retrieved": a["retrieved"],
            "gold_page_text": {f"{d} p{p}": pages.get((d, p), "") for d, p in gold},
        })
    return failures, unflagged


def sheet_rows(failures: list[dict]) -> list[dict]:
    """The rows of the labelling sheet (failure_labels.csv): you fill in `bucket` and `note`."""
    return [{"id": f["id"], "type": f["type"], "flags": ";".join(f["flags"]), "suggested": f["suggested"] or "",
             "bucket": "", "note": ""} for f in failures]


def count_by_bucket(label_rows: list[dict]) -> dict[str, int]:
    counts = {k: 0 for k in BUCKET_KEYS}
    for r in label_rows:
        counts[r["bucket"]] += 1
    return counts