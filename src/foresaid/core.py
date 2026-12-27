"""Expectations, approvals and receipts. Nothing in this file knows about any one kind of software."""
from __future__ import annotations

import hashlib
import json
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
    body = {"reviewer": reviewer, "expectations_sha256": sha256(expectations), "seen_code": bool(seen_code), "approved_at": now()}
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
            bytes.fromhex(approval["signature"]), canonical(body))
    except (InvalidSignature, ValueError, KeyError):
        return "signature does not match"
    if approval["expectations_sha256"] != sha256(expectations):
        return "expectations changed after approval"
    if approval.get("seen_code") is not False:
        return "reviewer had seen the code"
    return "approved"


# ---------------------------------------------------------------- receipts
def run(expectations, target, approval: dict | None = None, reviewers: dict | None = None) -> dict:
    """Run every case against the target and return a receipt."""
    doc = load_expectations(expectations)
    file_part = str(target).split("::")[0]
    observed, engine = ADAPTERS[doc["kind"]](target, doc["requirements"])
    status = approval_status(expectations, approval, reviewers)
    results = [r["outcome"] for r in observed]
    if "fail" in results:
        verdict = "FAILED"
    elif "unsupported" in results or status != "approved":
        verdict = "UNRESOLVED"
    else:
        verdict = "PASSED"
    return {
        "foresaid": __version__,
        "verdict": verdict,
        "approval": status,
        "reviewer": (approval or {}).get("reviewer"),
        "expectations_sha256": sha256(expectations),
        "target": Path(file_part).name,
        "target_sha256": sha256(file_part),
        "engine": engine,
        "run_at": now(),
        "counts": {k: results.count(k) for k in ("pass", "fail", "unsupported")},
        "cases": observed,
    }


def receipt_status(receipt: dict, expectations, target) -> str:
    """'CURRENT', or 'STALE' with the file that moved."""
    moved = []
    if receipt["expectations_sha256"] != sha256(expectations):
        moved.append("expectations")
    if receipt["target_sha256"] != sha256(str(target).split("::")[0]):
        moved.append("target")
    return "CURRENT" if not moved else "STALE: " + " and ".join(moved) + " changed since this receipt"
