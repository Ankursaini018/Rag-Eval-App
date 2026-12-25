import pytest

from rag.failures import BUCKET_KEYS, BUCKETS, collect_failures, count_by_bucket, sheet_rows


def golden(qid, type="single_fact", gold=(("a.html", 1),), question="Question?"):
    return {"id": qid, "type": type, "question": question, "answer": None if type == "unanswerable" else "ref",
            "gold": [{"doc": d, "page": p} for d, p in gold]}


def answer(qid, refused=False, text="model answer"):
    return {"id": qid, "answer": text, "refused": refused, "retrieved": [{"doc": "a.html", "page": 1, "text": "t", "score": 0.9}]}


def retrieved(pages):
    return {"retrieved": [list(p) for p in pages]}


X = [("x.html", i) for i in range(1, 11)]     # ten pages that are not the gold page


def run(entries, retrieval, answers, judgments):
    return collect_failures(entries, retrieval, answers, judgments, pages={("a.html", 1): "page text"})


def test_clean_answer_is_not_a_failure_and_goes_to_the_unflagged_list():
    f, u = run([golden("q001")], {"q001": retrieved([("a.html", 1)] + X)}, {"q001": answer("q001")},
               {"q001": {"verdict": "yes"}})
    assert f == [] and [x["id"] for x in u] == ["q001"]


def test_gold_page_absent_from_top_ten_is_retrieval_miss():
    f, _ = run([golden("q001")], {"q001": retrieved(X)}, {"q001": answer("q001")}, {"q001": {"verdict": "yes"}})
    assert f[0]["flags"] == ["retrieval_miss"] and f[0]["suggested"] == "retrieval_miss"
    assert f[0]["gold_ranks"] == {"a.html p1": None} and f[0]["missing_from_top5"] == ["a.html p1"]


def test_gold_page_at_rank_seven_is_ranking_low():
    ranking = X[:6] + [("a.html", 1)] + X[6:9]
    f, _ = run([golden("q001")], {"q001": retrieved(ranking)}, {"q001": answer("q001")}, {"q001": {"verdict": "yes"}})
    assert f[0]["suggested"] == "ranking_low" and f[0]["gold_ranks"] == {"a.html p1": 7}


def test_multi_chunk_with_one_page_missing_is_a_failure():
    e = golden("q001", "multi_chunk", gold=(("a.html", 1), ("b.html", 2)))
    f, _ = run([e], {"q001": retrieved([("a.html", 1)] + X)}, {"q001": answer("q001")}, {"q001": {"verdict": "yes"}})
    assert f[0]["missing_from_top5"] == ["b.html p2"] and f[0]["suggested"] == "retrieval_miss"


def test_unfaithful_answer_with_good_retrieval_is_unfaithful_generation():
    f, _ = run([golden("q001")], {"q001": retrieved([("a.html", 1)] + X)}, {"q001": answer("q001")},
               {"q001": {"verdict": "no", "reason": "invented a default"}})
    assert f[0]["flags"] == ["unfaithful"] and f[0]["suggested"] == "unfaithful_generation"
    assert f[0]["judge_reason"] == "invented a default"


def test_when_retrieval_and_judge_both_fail_the_upstream_cause_is_suggested():
    f, _ = run([golden("q001")], {"q001": retrieved(X)}, {"q001": answer("q001")}, {"q001": {"verdict": "no"}})
    assert f[0]["flags"] == ["retrieval_miss", "unfaithful"] and f[0]["suggested"] == "retrieval_miss"


def test_refusal_problems_both_directions():
    over = golden("q001")
    unans = golden("q002", "unanswerable", gold=())
    f, u = run([over, unans, golden("q003", "unanswerable", gold=())],
               {"q001": retrieved([("a.html", 1)] + X)},
               {"q001": answer("q001", refused=True), "q002": answer("q002"), "q003": answer("q003", refused=True)},
               {})
    assert {x["id"]: x["flags"] for x in f} == {"q001": ["over_refusal"], "q002": ["no_refusal"]}
    assert all(x["suggested"] == "refusal_error" for x in f)
    assert u == []                                   # q003 refused an unanswerable question: correct, not listed


def test_refusal_caused_by_a_retrieval_miss_is_blamed_on_retrieval():
    f, _ = run([golden("q001")], {"q001": retrieved(X)}, {"q001": answer("q001", refused=True)}, {})
    assert f[0]["flags"] == ["retrieval_miss", "over_refusal"] and f[0]["suggested"] == "retrieval_miss"


def test_sheet_rows_and_counts():
    f, _ = run([golden("q001")], {"q001": retrieved(X)}, {"q001": answer("q001")}, {})
    rows = sheet_rows(f)
    assert rows == [{"id": "q001", "type": "single_fact", "flags": "retrieval_miss",
                     "suggested": "retrieval_miss", "bucket": "", "note": ""}]
    rows[0]["bucket"] = "parsing"
    counts = count_by_bucket(rows)
    assert counts["parsing"] == 1 and sum(counts.values()) == 1


def test_buckets_have_unique_keys_and_a_planned_fix():
    assert len(BUCKET_KEYS) == len(set(BUCKET_KEYS)) == 9
    assert all(b.meaning and b.fix for b in BUCKETS)