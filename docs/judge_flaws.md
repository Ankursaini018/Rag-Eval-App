# Judge flaws found (judge_v1)

Checked on 20 answers I graded by hand, blind to the judge's verdicts.
Agreement: X/20 (XX%). Judge too lenient: X. Judge too strict: X. (`results/judge_check/agreement_v1.json`)

## Flaw 1: <short name, e.g. "accepts invented numbers">
- **Type:** judge too lenient / too strict
- **Example:** q0XX. Question: "..." Answer: "..."
- **What the judge said:** "..."
- **What is actually the case:** (which claim is not in the passages, or is supported after all)
- **Why it matters:** (faithfulness is overstated / understated by roughly N answers)
- **Possible fix:** (a rule to add to the prompt)

## Flaw 2: ...

## Limits of this check
- Only 20 labels, so every number here is rough (one answer = 5 points).
- Same model generates and judges, so it may favour its own style.
- I graded alone; a second grader would tell me how subjective my labels are.