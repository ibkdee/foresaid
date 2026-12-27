"""Regression cases for the 0.1.1 receipt trust boundary."""

import json
import pytest
from foresaid import core


@pytest.fixture
def signed_python(tmp_path):
    target = tmp_path / "target.py"
    target.write_text("def good(): return 1\ndef bad(): return 2\n")
    spec = tmp_path / "expect.yaml"
    spec.write_text(
        "kind: python\nrequirements:\n- id: R\n  text: return 1\n  source: note\n  cases:\n  - expect: 1\n"
    )
    dependency = tmp_path / "input.csv"
    dependency.write_text("1\n")
    reviewer = tmp_path / "reviewer.pem"
    runner = tmp_path / "runner.pem"
    reviewers = {"r": {"public_key": core.new_key(reviewer)}}
    runners = {"ci": {"public_key": core.new_key(runner)}}
    approval = core.approve(spec, reviewer, "r", False)
    target = str(target)
    receipt = core.run(
        spec,
        target + "::good",
        approval,
        reviewers,
        dependencies=[dependency],
        receipt_key=runner,
        runner="ci",
    )
    return spec, target, dependency, receipt, reviewers, runners


def check(data, **changes):
    s, t, d, r, reviewers, runners = data
    args = dict(
        receipt=r, expectations=s, target=t + "::good", dependencies=[d], reviewers=reviewers, runners=runners
    )
    return core.receipt_status(**(args | changes))


def test_signed_receipt_roundtrip(signed_python):
    assert check(signed_python, receipt=json.loads(json.dumps(signed_python[3]))) == "CURRENT"


def test_selector_change_is_stale(signed_python):
    assert check(signed_python, target=signed_python[1] + "::bad").startswith("STALE")


def test_tampering_invalidates_signature(signed_python):
    r = dict(signed_python[3], verdict="FAILED")
    assert check(signed_python, receipt=r).startswith("UNVERIFIED")


def test_unsigned_receipt_is_unverified(signed_python):
    r = dict(signed_python[3])
    r.pop("signature")
    assert check(signed_python, receipt=r).startswith("UNVERIFIED")


def test_no_runner_trust_is_unverified(signed_python):
    assert check(signed_python, runners=None).startswith("UNVERIFIED")


def test_revoked_reviewer_is_unverified(signed_python):
    trust = {"r": dict(signed_python[4]["r"], revoked=True)}
    assert check(signed_python, reviewers=trust).startswith("UNVERIFIED")


def test_revoked_runner_is_unverified(signed_python):
    trust = {"ci": dict(signed_python[5]["ci"], revoked=True)}
    assert check(signed_python, runners=trust).startswith("UNVERIFIED")


def test_dependency_change_is_stale(signed_python):
    signed_python[2].write_text("2\n")
    assert check(signed_python).startswith("STALE")


def test_dependency_omission_is_stale(signed_python):
    assert check(signed_python, dependencies=[]).startswith("STALE")


def test_missing_dependency_is_unverified(signed_python):
    signed_python[2].unlink()
    assert check(signed_python).startswith("UNVERIFIED")


def test_expectations_change_is_stale(signed_python):
    with signed_python[0].open("a") as f:
        f.write("# changed\n")
    assert check(signed_python).startswith("STALE")


def test_missing_function_is_unresolved(signed_python):
    spec, target, *_ = signed_python
    r = core.run(spec, target + "::missing")
    assert r["counts"]["unsupported"] == 1 and r["verdict"] == "UNRESOLVED"


def test_runtime_change_is_stale(signed_python, monkeypatch):
    monkeypatch.setattr(core, "_runtime", lambda: {"different": "version"})
    assert check(signed_python).startswith("STALE")
