import json
from pathlib import Path

import pytest

from foresaid import core
from foresaid.adapters.xlsform import compile_form

EX = Path(__file__).parents[1] / "examples"
TRADE, YIELD = EX / "trade_survey", EX / "yield_conversion"
SPEC = TRADE / "expectations.yaml"


@pytest.fixture
def signed(tmp_path):
    public = core.new_key(tmp_path / "r.pem")
    return core.approve(SPEC, tmp_path / "r.pem", "reviewer", seen_code=False), {
        "reviewer": {"public_key": public}
    }


def test_both_forms_satisfy_the_standard_validator(tmp_path):
    for form in ("correct", "faulty"):
        assert compile_form(TRADE / f"{form}.xlsx", tmp_path / f"{form}.xml")[0]


def test_expectations_catch_the_fault_the_validator_accepts(signed):
    receipt = core.run(SPEC, TRADE / "faulty.xlsx", *signed)
    assert receipt["verdict"] == "FAILED" and receipt["counts"]["fail"] == 2


def test_tests_read_off_the_faulty_form_agree_with_it():
    assert core.run(TRADE / "tests_read_off_the_form.yaml", TRADE / "faulty.xlsx")["counts"]["fail"] == 0


def test_correct_form_passes_only_with_approval(signed):
    assert core.run(SPEC, TRADE / "correct.xlsx", *signed)["verdict"] == "PASSED"
    assert core.run(SPEC, TRADE / "correct.xlsx")["verdict"] == "UNRESOLVED"


def test_receipt_goes_stale_when_the_form_changes(signed, tmp_path):
    key = tmp_path / "runner.pem"
    runners = {"ci": {"public_key": core.new_key(key)}}
    receipt = json.loads(
        json.dumps(core.run(SPEC, TRADE / "correct.xlsx", *signed, receipt_key=key, runner="ci"))
    )
    trust = dict(reviewers=signed[1], runners=runners)
    assert core.receipt_status(receipt, SPEC, TRADE / "correct.xlsx", **trust) == "CURRENT"
    assert core.receipt_status(receipt, SPEC, TRADE / "faulty.xlsx", **trust).startswith("STALE")


def test_approval_is_refused_when_it_should_be(signed, tmp_path):
    approval, trust = signed
    edited = tmp_path / "edited.yaml"
    edited.write_text(SPEC.read_text().replace("expect: hidden", "expect: visible", 1))
    other = core.new_key(tmp_path / "other.pem")
    assert core.approval_status(SPEC, approval, trust) == "approved"
    assert core.approval_status(edited, approval, trust) == "expectations changed after approval"
    assert core.approval_status(SPEC, approval, {}) == "reviewer not trusted by this project"
    assert (
        core.approval_status(SPEC, approval, {"reviewer": {"public_key": other}})
        == "signature does not match"
    )
    assert "revoked" in core.approval_status(
        SPEC, approval, {"reviewer": {**trust["reviewer"], "revoked": True}}
    )
    assert (
        core.approval_status(SPEC, {**approval, "approved_at": "2020"}, trust) == "signature does not match"
    )


def test_unknown_question_is_unsupported_never_a_pass(tmp_path):
    spec = tmp_path / "s.yaml"
    spec.write_text(SPEC.read_text().replace("question: import_value", "question: missing"))
    receipt = core.run(spec, TRADE / "correct.xlsx")
    assert (
        receipt["counts"] == {"pass": 0, "fail": 0, "unsupported": 4} and receipt["verdict"] == "UNRESOLVED"
    )


def test_same_receipt_works_for_a_python_function():
    receipt = core.run(YIELD / "expectations.yaml", f"{YIELD / 'yields.py'}::tonnes_per_hectare")
    assert [c["outcome"] for c in receipt["cases"]] == ["fail", "pass"]


def test_requirement_without_a_source_is_rejected(tmp_path):
    spec = tmp_path / "s.yaml"
    spec.write_text(
        SPEC.read_text().replace("    source: Survey design note, trade module, paragraph 2\n", "")
    )
    with pytest.raises(core.ExpectationError):
        core.load_expectations(spec)


def test_a_reviewer_who_saw_the_code_cannot_settle_the_result(tmp_path):
    trust = {"reviewer": {"public_key": core.new_key(tmp_path / "r.pem")}}
    approval = core.approve(SPEC, tmp_path / "r.pem", "reviewer", seen_code=True)
    receipt = core.run(SPEC, TRADE / "correct.xlsx", approval, trust)
    assert receipt["approval"] == "reviewer had seen the code" and receipt["verdict"] == "UNRESOLVED"


def test_a_hidden_question_is_unsupported_rather_than_refused(tmp_path):
    spec = tmp_path / "s.yaml"
    spec.write_text("""kind: xlsform
requirements:
  - id: H1
    text: The value of imports can be entered.
    source: Survey design note
    cases:
      - {given: {imports: "no"}, question: import_value, answer: 5, expect: refused}
      - {given: {imports: "yes"}, question: import_value, answer: 5, expect: accepted}
""")
    assert core.run(spec, TRADE / "correct.xlsx")["counts"] == {"pass": 1, "fail": 0, "unsupported": 1}
