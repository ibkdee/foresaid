"""Expectations, approvals and receipts. Nothing in this file knows about any one kind of software."""

from __future__ import annotations

import hashlib
import json
import platform
from importlib.metadata import version
from datetime import datetime, timezone
from pathlib import Path

import yaml
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from . import __version__
from .adapters import python_function, xlsform

ADAPTERS = {"xlsform": xlsform.run, "python": python_function.run}


class ExpectationError(ValueError):
    """The expectations file is incomplete or malformed."""


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def load_expectations(path) -> dict:
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("kind") not in ADAPTERS:
        raise ExpectationError(f"'kind' must be one of {sorted(ADAPTERS)}")
    requirements = doc.get("requirements") or []
    if not requirements:
        raise ExpectationError("at least one requirement is needed")
    seen = set()
    for r in requirements:
        for field in ("id", "text", "source", "cases"):
            if not r.get(field):
                raise ExpectationError(f"requirement {r.get('id', '?')} has no '{field}'")
        if r["id"] in seen:
            raise ExpectationError(f"requirement id {r['id']} is used twice")
        seen.add(r["id"])
    return doc


# ---------------------------------------------------------------- approvals
def new_key(path) -> str:
    """Write a private key and return the public half for the project's reviewers file."""
    key = Ed25519PrivateKey.generate()
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    path.write_bytes(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    path.chmod(0o600)
    return key.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw).hex()


def approve(expectations, key_path, reviewer: str, seen_code: bool) -> dict:
    """Sign the expectations. The reviewer declares whether they had seen the code; the tool records the answer."""
    load_expectations(expectations)
    key = ser.load_pem_private_key(Path(key_path).read_bytes(), password=None)
    body = {
        "reviewer": reviewer,
        "expectations_sha256": sha256(expectations),
        "seen_code": bool(seen_code),
        "approved_at": now(),
    }
    return {**body, "signature": key.sign(canonical(body)).hex()}


def approval_status(expectations, approval: dict | None, reviewers: dict | None) -> str:
    """'approved', or the reason the expectations cannot be treated as approved."""
    if not approval:
        return "no approval"
    entry = (reviewers or {}).get(approval.get("reviewer"))
    if not entry:
        return "reviewer not trusted by this project"
    if entry.get("revoked"):
        return "reviewer's key has been revoked"
    body = {k: v for k, v in approval.items() if k != "signature"}
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(entry["public_key"])).verify(
            bytes.fromhex(approval["signature"]), canonical(body)
        )
    except (InvalidSignature, ValueError, TypeError, KeyError):
        return "signature does not match"
    if approval["expectations_sha256"] != sha256(expectations):
        return "expectations changed after approval"
    if approval.get("seen_code") is not False:
        return "reviewer had seen the code"
    return "approved"


# ---------------------------------------------------------------- receipts
def _inputs(target, dependencies=()):
    file_part, sep, selector = str(target).partition("::")
    root = Path(file_part).resolve().parent
    manifest = {}
    for f in dependencies:
        path = Path(f).resolve()
        name = path.relative_to(root).as_posix()
        manifest[name] = sha256(path)
    return {
        "target": Path(file_part).name,
        "selector": selector if sep else None,
        "target_sha256": sha256(file_part),
        "dependencies": manifest,
    }


def _runtime():
    return {
        "python": platform.python_version(),
        "foresaid": __version__,
        "odk_validator_sha256": sha256(xlsform.JAR),
        **{p: version(p) for p in ("pyxform", "JPype1", "openpyxl", "cryptography", "PyYAML")},
    }


def _signed(body, key_path):
    key = ser.load_pem_private_key(Path(key_path).read_bytes(), password=None)
    return {**body, "signature": key.sign(canonical(body)).hex()}


def _verify_signature(receipt, runners):
    entry = (runners or {}).get(receipt.get("runner"))
    if not entry or entry.get("revoked"):
        return False
    try:
        body = {k: v for k, v in receipt.items() if k != "signature"}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(entry["public_key"])).verify(
            bytes.fromhex(receipt["signature"]), canonical(body)
        )
        return True
    except (InvalidSignature, ValueError, TypeError, KeyError):
        return False


def run(
    expectations, target, approval=None, reviewers=None, *, dependencies=(), receipt_key=None, runner=None
):
    """Run cases; optionally sign a receipt with a separately trusted runner key."""
    if bool(receipt_key) != bool(runner):
        raise ValueError("receipt_key and runner must be supplied together")
    doc = load_expectations(expectations)
    inputs = _inputs(target, dependencies)
    spec_hash = sha256(expectations)
    observed, engine = ADAPTERS[doc["kind"]](target, doc["requirements"])
    status = approval_status(expectations, approval, reviewers)
    results = [r["outcome"] for r in observed]
    stable = inputs == _inputs(target, dependencies) and spec_hash == sha256(expectations)
    if not stable:
        verdict = "UNRESOLVED"
    elif "fail" in results:
        verdict = "FAILED"
    elif "unsupported" in results or status != "approved" or not results:
        verdict = "UNRESOLVED"
    else:
        verdict = "PASSED"
    receipt = {
        "schema": 2,
        "foresaid": __version__,
        "verdict": verdict,
        "approval": status,
        "approval_record": approval,
        "reviewer": (approval or {}).get("reviewer"),
        "expectations_sha256": spec_hash,
        **inputs,
        "runtime": _runtime(),
        "inputs_stable": stable,
        "engine": engine,
        "run_at": now(),
        "counts": {k: results.count(k) for k in ("pass", "fail", "unsupported")},
        "cases": observed,
        "runner": runner,
    }
    return _signed(receipt, receipt_key) if receipt_key else receipt


def receipt_status(receipt, expectations, target, *, reviewers=None, runners=None, dependencies=()):
    """Check signed evidence against current inputs and current trust, never embedded trust."""
    if not isinstance(receipt, dict) or receipt.get("schema") != 2:
        return "UNVERIFIED: unsupported receipt schema"
    if not _verify_signature(receipt, runners):
        return "UNVERIFIED: missing, revoked or invalid runner signature"
    try:
        if not receipt.get("inputs_stable"):
            return "UNVERIFIED: inputs changed during execution"
        if receipt["expectations_sha256"] != sha256(expectations):
            return "STALE: expectations changed"
        current = _inputs(target, dependencies)
        for k, v in current.items():
            if receipt.get(k) != v:
                return "STALE: " + k + " changed"
        if receipt["runtime"] != _runtime():
            return "STALE: runtime versions changed"
        if approval_status(expectations, receipt.get("approval_record"), reviewers) != "approved":
            return "UNVERIFIED: approval is not currently trusted"
        return "CURRENT"
    except (OSError, ValueError, TypeError, KeyError):
        return "UNVERIFIED: input or receipt could not be checked"
