import pytest
from evals.run_evals import EvalResult, evaluate, load_cases, main, score_outputs
from tests.conftest import FakeLLMClient, completion, make_settings

VALID_OTHER = '{"category": "other", "urgency": "normal", "suggested_team": "general", "confidence": 0.3, "reason": "Unclear message."}'


def test_cases_file_shape():
    cases = load_cases()
    assert len(cases) == 8 and len({c["id"] for c in cases}) == 8
    assert {c["tag"] for c in cases} >= {"ambiguous", "when_unsure"}
    assert all(c["expected_category"] in {"billing", "bug", "feature", "other"} for c in cases)


def test_score_outputs_only_key_field_counts():
    cases = load_cases()
    perfect = {
        c["id"]: {
            "category": c["expected_category"],
            "urgency": c["expected_urgency"],
            "suggested_team": c["expected_team"],
        }
        for c in cases
    }
    r = score_outputs(cases, perfect)
    assert (r.matched, r.total, r.percentage, r.failures) == (8, 8, 100.0, [])
    shifted = {k: {**v, "urgency": "low", "suggested_team": "general"} for k, v in perfect.items()}
    assert score_outputs(cases, shifted).matched == 8
    wrong = dict(perfect)
    wrong["bug-export-crash"] = {"category": "feature"}
    wrong["unsure-vague"] = None
    r = score_outputs(cases, wrong)
    assert (r.matched, r.total, r.percentage) == (6, 8, 75.0)
    assert r.failures == ["bug-export-crash", "unsure-vague"]


def test_evaluate_refuses_stub_mode(tmp_path):
    with pytest.raises(RuntimeError, match="Refusing to run evals in stub mode."):
        evaluate(make_settings(tmp_path, llm_stub=True), client=FakeLLMClient([]))


def test_evaluate_runs_all_cases_through_endpoint(prompt_base):
    import json as _json

    cases = load_cases()
    responses = []
    for c in cases:
        cat = "feature" if c["id"] == "bug-export-crash" else c["expected_category"]
        responses.append(
            completion(
                _json.dumps(
                    {
                        "category": cat,
                        "urgency": "normal",
                        "suggested_team": "general",
                        "confidence": 0.5,
                        "reason": "Evaluation output.",
                    }
                )
            )
        )
    settings = make_settings(prompt_base, llm_stub=False)
    fake = FakeLLMClient(responses)
    result = evaluate(settings, client=fake, sink=lambda record: None)
    assert len(fake.calls) == 8
    assert (result.matched, result.total, result.percentage, result.failures) == (7, 8, 87.5, ["bug-export-crash"])


def test_main_prints_failures_and_score(tmp_path, monkeypatch, capsys):
    import evals.run_evals as runner

    monkeypatch.setattr(runner, "load_settings", lambda: make_settings(tmp_path, llm_stub=False))
    monkeypatch.setattr(
        runner,
        "evaluate",
        lambda settings, client=None, sink=None: EvalResult(
            matched=7, total=8, percentage=87.5, failures=["bug-export-crash"]
        ),
    )
    main()
    assert capsys.readouterr().out == (
        "bug-export-crash\n"
        "Score: 7/8 (87.5%) on key field 'category' (prompt triage-v1)\n"
    )


def test_main_reports_stub_refusal_and_exits_2(tmp_path, monkeypatch, capsys):
    import evals.run_evals as runner

    monkeypatch.setattr(runner, "load_settings", lambda: make_settings(tmp_path, llm_stub=True))
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert "Refusing to run evals in stub mode." in capsys.readouterr().err
