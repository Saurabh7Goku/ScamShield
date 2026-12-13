"""Guard against regressions: the rules-only accuracy check must not get worse than the recorded baseline.
Raise these floors when the rules improve; never lower them to make a change pass."""
from eval.run import evaluate, load_cases


def test_cases_are_well_formed():
    cases = load_cases()
    assert len({c["id"] for c in cases}) == len(cases)
    assert {c["label"] for c in cases} == {"scam", "genuine"}


def test_rules_only_accuracy_floor(monkeypatch):
    import app.pipeline as pipeline
    monkeypatch.setattr(pipeline, "analyze_text", lambda t, facts="": None)
    res = evaluate(use_ai=False)
    assert res["confusion"]["genuine_flagged"] == 0  # never call a genuine offer a scam
    assert res["recall"] >= 0.68
    assert res["warned_rate"] >= 0.84
