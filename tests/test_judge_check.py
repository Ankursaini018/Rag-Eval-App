import pytest

from rag.judge_check import (compute_agreement, load_labels, render_grading_markdown, select_sample,
                             write_labels_template)


def make(n_yes, n_no, refused=0):
    answers, judgments = [], []
    for i in range(n_yes + n_no + refused):
        qid = f"q{i:03d}"
        is_refused = i >= n_yes + n_no
        answers.append({"id": qid, "type": "single_fact", "question": f"Question {i}?", "answer": f"Answer {i}",
                        "refused": is_refused,
                        "retrieved": [{"doc": "a.html", "page": 1, "text": f"Passage text {i}"}]})
        if not is_refused:
            judgments.append({"id": qid, "verdict": "yes" if i < n_yes else "no", "reason": f"reason {i}",
                              "judge_version": "judge_v1"})
    return answers, judgments


def test_sample_takes_half_no_when_there_are_plenty_and_is_reproducible():
    answers, judgments = make(30, 14)
    ids = select_sample(answers, judgments, n=20, seed=13)
    verdict = {j["id"]: j["verdict"] for j in judgments}
    assert len(ids) == len(set(ids)) == 20
    assert sum(verdict[i] == "no" for i in ids) == 10
    assert ids == select_sample(answers, judgments, n=20, seed=13)
    assert ids != select_sample(answers, judgments, n=20, seed=14)


def test_sample_takes_every_no_when_the_judge_failed_few_answers():
    answers, judgments = make(38, 4)
    ids = select_sample(answers, judgments, n=20)
    verdict = {j["id"]: j["verdict"] for j in judgments}
    assert sum(verdict[i] == "no" for i in ids) == 4 and len(ids) == 20


def test_sample_never_includes_refusals_and_needs_enough_answers():
    answers, judgments = make(15, 10, refused=6)
    refused = {a["id"] for a in answers if a["refused"]}
    assert not refused & set(select_sample(answers, judgments, n=20))
    with pytest.raises(ValueError):
        select_sample(*make(5, 5), n=20)


def test_grading_sheet_is_blind_to_the_judge_verdict():
    answers, judgments = make(3, 1)
    md = render_grading_markdown(["q000", "q003"], answers)
    assert "Passage text 0" in md and "Answer 3" in md and "[1] (source: a.html, page 1)" in md
    assert "judge" not in md.lower() and "reason" not in md.lower()   # nothing from the judge


def test_labels_template_and_loading(tmp_path):
    path = tmp_path / "labels.csv"
    write_labels_template(["q001", "q002"], path)
    with pytest.raises(ValueError, match="label must be yes or no"):
        load_labels(path)                                              # blank labels are rejected
    path.write_text("id,label,note\nq001,Yes,\nq002,N,\"invented a number, 10 days\"\n", encoding="utf-8")
    labels = load_labels(path, ["q001", "q002"])
    assert labels["q001"]["label"] == "yes" and labels["q002"] == {"label": "no", "note": "invented a number, 10 days"}
    with pytest.raises(ValueError, match="missing"):
        load_labels(path, ["q001", "q002", "q003"])


def test_agreement_numbers_matrix_and_disagreement_kinds():
    answers, judgments = make(2, 2)          # q000 yes, q001 yes, q002 no, q003 no
    labels = {"q000": {"label": "yes", "note": ""},      # agree
              "q001": {"label": "no", "note": "invented"},     # judge too lenient
              "q002": {"label": "yes", "note": ""},      # judge too strict
              "q003": {"label": "no", "note": ""}}       # agree
    r = compute_agreement(labels, judgments, answers)
    assert (r["n"], r["agree"], r["agreement"]) == (4, 2, 0.5)
    assert r["matrix"] == {"judge_yes_me_yes": 1, "judge_yes_me_no": 1, "judge_no_me_yes": 1, "judge_no_me_no": 1}
    assert r["judge_too_lenient"] == 1 and r["judge_too_strict"] == 1
    kinds = {d["id"]: d["kind"] for d in r["disagreements"]}
    assert kinds == {"q001": "judge too lenient", "q002": "judge too strict"}
    assert r["disagreements"][0]["judge_reason"] == "reason 1" and r["judge_versions"] == ["judge_v1"]


def test_agreement_needs_a_verdict_for_every_labelled_answer():
    answers, judgments = make(1, 0)
    with pytest.raises(ValueError, match="no verdict"):
        compute_agreement({"q999": {"label": "yes", "note": ""}}, judgments, answers)