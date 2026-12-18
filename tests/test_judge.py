from rag import judge
from rag.llm import LLMResult

RETRIEVED = [{"doc": "a.html", "page": 3, "text": "Refunds take ten days."},
             {"doc": "b.html", "page": 1, "text": "Support is open on weekdays."}]


def test_parse_verdict_yes_no_and_reason():
    assert judge.parse_verdict("REASON: all claims supported\nVERDICT: YES") == (True, "all claims supported")
    assert judge.parse_verdict("REASON: invented a number\nVERDICT: NO") == (False, "invented a number")


def test_parse_verdict_is_forgiving_about_format_but_not_about_missing_verdicts():
    assert judge.parse_verdict("reason: ok\nverdict: **yes**")[0] is True
    assert judge.parse_verdict("VERDICT: NO.")[0] is False
    assert judge.parse_verdict("I think it is fine")[0] is None
    assert judge.parse_verdict("")[0] is None
    assert judge.parse_verdict("VERDICT: MAYBE")[0] is None


def test_the_last_verdict_wins():
    assert judge.parse_verdict("VERDICT: YES ... on reflection\nVERDICT: NO")[0] is False


def test_message_contains_numbered_passages_question_and_answer():
    msg = judge.build_judge_message("How long?", RETRIEVED, "Ten days [1].")
    assert "[1] (source: a.html, page 3)\nRefunds take ten days." in msg
    assert "[2] (source: b.html, page 1)" in msg
    assert msg.endswith("Question: How long?\n\nAnswer: Ten days [1].")


def test_judge_answer_calls_the_llm_with_the_rubric(monkeypatch):
    seen = {}

    def fake_complete(system, user):
        seen["system"], seen["user"] = system, user
        return LLMResult("REASON: supported\nVERDICT: YES", 120, 9)

    monkeypatch.setattr(judge, "complete", fake_complete)
    j = judge.judge_answer("How long?", RETRIEVED, "Ten days [1].")
    assert j.verdict is True and j.reason == "supported" and (j.input_tokens, j.output_tokens) == (120, 9)
    assert "VERDICT: YES or VERDICT: NO" in seen["system"] and "Ten days [1]." in seen["user"]


def test_unparseable_reply_gives_none_and_keeps_the_raw_text(monkeypatch):
    monkeypatch.setattr(judge, "complete", lambda s, u: LLMResult("hmm", 1, 1))
    j = judge.judge_answer("q", RETRIEVED, "a")
    assert j.verdict is None and j.raw == "hmm"



def test_prompt_versions_are_kept_and_judge_answer_uses_the_requested_one(monkeypatch):
    assert judge.JUDGE_PROMPTS["judge_v1"] == judge.JUDGE_SYSTEM_PROMPT
    seen = {}
    monkeypatch.setattr(judge, "complete", lambda s, u: seen.update(system=s) or LLMResult("VERDICT: YES", 1, 1))
    monkeypatch.setitem(judge.JUDGE_PROMPTS, "judge_vX", "OTHER RUBRIC")
    judge.judge_answer("q", RETRIEVED, "a", version="judge_vX")
    assert seen["system"] == "OTHER RUBRIC"
    judge.judge_answer("q", RETRIEVED, "a")
    assert seen["system"] == judge.JUDGE_SYSTEM_PROMPT


def test_v2_is_v1_plus_extra_rules_and_v1_is_untouched():
    v1, v2 = judge.JUDGE_PROMPTS["judge_v1"], judge.JUDGE_PROMPTS["judge_v2"]
    assert v1 == judge.JUDGE_SYSTEM_PROMPT and "6." not in v1
    assert v2 != v1 and judge.EXTRA_RULES_V2 in v2
    assert v2.startswith(v1.split("\n\nReply in exactly two lines:")[0])   # rules 1-5 are the same
    assert v2.endswith("VERDICT: YES or VERDICT: NO")                         # same reply format