import pytest

from rag.answer_eval import (append_row, finished_judgment_ids, generate_answers, judge_rows, read_rows,
                             summarize_faithfulness)
from rag.judge import Judgment
from rag.search import Hit

ENTRIES = [{"id": "q001", "type": "single_fact", "question": "How long?"},
           {"id": "q002", "type": "tricky", "question": "Which one?"},
           {"id": "q003", "type": "unanswerable", "question": "Capital of France?"}]


def fake_search(q, k):
    return [Hit("a::p1::c0", "a.html", 1, "Refunds take ten days.", 0.9)][:k]


def fake_answer(q, hits):
    if "France" in q:
        return {"answer": "I don't know based on the provided documents.", "refused": True, "citations": [],
                "input_tokens": 10, "output_tokens": 5}
    return {"answer": "Ten days [1].", "refused": False,
            "citations": [{"n": 1, "chunk_id": "a::p1::c0", "doc": "a.html", "page": 1, "text": "x"}],
            "input_tokens": 100, "output_tokens": 8}


def test_generate_answers_builds_rows_and_skips_done_ids():
    rows = generate_answers(ENTRIES, fake_search, fake_answer, 5, "m", done_ids={"q001"})
    assert [r["id"] for r in rows] == ["q002", "q003"]
    r = rows[0]
    assert r["cited"] == [{"n": 1, "chunk_id": "a::p1::c0", "doc": "a.html", "page": 1}]   # no text copy
    assert r["retrieved"][0]["text"] == "Refunds take ten days." and r["model"] == "m"
    assert rows[1]["refused"] is True


def test_rows_are_saved_one_by_one_so_a_crash_loses_nothing(tmp_path):
    path = tmp_path / "answers.jsonl"

    def exploding_answer(q, hits):
        if q == "Which one?":
            raise RuntimeError("daily quota used up")
        return fake_answer(q, hits)

    with pytest.raises(RuntimeError):
        generate_answers(ENTRIES, fake_search, exploding_answer, 5, "m", on_row=lambda r: append_row(path, r))
    assert [r["id"] for r in read_rows(path)] == ["q001"]          # q001 was saved before the crash
    done = {r["id"] for r in read_rows(path)}
    rest = generate_answers(ENTRIES, fake_search, fake_answer, 5, "m", done_ids=done)
    assert [r["id"] for r in rest] == ["q002", "q003"]              # resume continues where it stopped


def make_answers():
    return generate_answers(ENTRIES, fake_search, fake_answer, 5, "m")


def test_judge_rows_skips_refusals_and_records_the_verdict():
    calls = []

    def fake_judge(q, retrieved, answer):
        calls.append(q)
        return Judgment(True, "supported", "raw", 50, 4)

    rows = judge_rows(make_answers(), fake_judge, "m")
    assert calls == ["How long?", "Which one?"]                     # the refusal was not judged
    assert rows[0]["verdict"] == "yes" and rows[0]["judge_version"] == "judge_v1"


def test_unparseable_verdict_is_stored_as_none_and_is_not_finished():
    rows = judge_rows(make_answers(), lambda q, r, a: Judgment(None, "", "???", 1, 1), "m")
    assert rows[0]["verdict"] is None and finished_judgment_ids(rows) == set()


def test_faithfulness_numbers():
    answers = make_answers() + [dict(make_answers()[0], id="q004", type="single_fact")]
    judgments = [{"id": "q001", "verdict": "yes", "judge_version": "judge_v1", "input_tokens": 1, "output_tokens": 1},
                 {"id": "q002", "verdict": "no", "judge_version": "judge_v1", "input_tokens": 1, "output_tokens": 1}]
    s = summarize_faithfulness(answers, judgments)
    o = s["overall"]
    assert (o["answers"], o["refused"], o["judged"], o["faithful"], o["pending"]) == (4, 1, 2, 1, 1)
    assert o["faithfulness"] == 0.5                                  # refusal and pending are not counted
    assert s["refusals"]["refused_on_unanswerable"] == 1 and s["refusals"]["unanswerable_total"] == 1
    assert s["by_type"]["single_fact"]["faithful"] == 1


def test_a_retry_replaces_an_unparseable_row_in_the_summary():
    answers = make_answers()[:1]
    bad = {"id": "q001", "verdict": None, "judge_version": "judge_v1", "input_tokens": 1, "output_tokens": 1}
    good = dict(bad, verdict="yes")
    latest = {}
    for j in [bad, good]:
        latest[j["id"]] = j
    assert summarize_faithfulness(answers, list(latest.values()))["overall"]["faithfulness"] == 1.0