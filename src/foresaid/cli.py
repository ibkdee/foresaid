"""Command line: foresaid key | approve | run | check"""

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import core


def _read(path, loader):
    return loader(Path(path).read_text(encoding="utf-8")) if path else None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="foresaid", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    k = sub.add_parser("key", help="make a reviewer key")
    k.add_argument("path")
    a = sub.add_parser("approve", help="sign an expectations file")
    a.add_argument("expectations")
    a.add_argument("--key", required=True)
    a.add_argument("--reviewer", required=True)
    a.add_argument(
        "--seen-code", choices=["yes", "no"], required=True, help="had you seen the code when you approved?"
    )
    a.add_argument("--out", required=True)
    r = sub.add_parser("run", help="run expectations and write a receipt")
    r.add_argument("expectations")
    r.add_argument("target")
    r.add_argument("--approval")
    r.add_argument("--reviewers")
    r.add_argument("--out")
    c = sub.add_parser("check", help="is this receipt still about these files?")
    c.add_argument("receipt")
    c.add_argument("expectations")
    c.add_argument("target")
    r.add_argument("--receipt-key")
    r.add_argument("--runner")
    c.add_argument("--reviewers")
    c.add_argument("--runners")
    for cmd in (r, c):
        cmd.add_argument(
            "--dependency", action="append", default=[], help="additional input file (repeatable)"
        )
    args = p.parse_args(argv)

    if args.command == "key":
        print("public_key:", core.new_key(args.path))
        return 0
    if args.command == "approve":
        signed = core.approve(args.expectations, args.key, args.reviewer, args.seen_code == "yes")
        Path(args.out).write_text(json.dumps(signed, indent=2) + "\n")
        print("approved", args.expectations)
        return 0
    if args.command == "check":
        status = core.receipt_status(
            _read(args.receipt, json.loads),
            args.expectations,
            args.target,
            reviewers=_read(args.reviewers, yaml.safe_load),
            runners=_read(args.runners, yaml.safe_load),
            dependencies=args.dependency,
        )
        print(status)
        return 0 if status == "CURRENT" else 1

    receipt = core.run(
        args.expectations,
        args.target,
        _read(args.approval, json.loads),
        _read(args.reviewers, yaml.safe_load),
        dependencies=args.dependency,
        receipt_key=args.receipt_key,
        runner=args.runner,
    )
    if args.out:
        Path(args.out).write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"{receipt['verdict']}  {receipt['target']}  (expectations: {receipt['approval']})")
    for row in receipt["cases"]:
        mark = {"pass": "ok  ", "fail": "FAIL", "unsupported": "??  "}[row["outcome"]]
        what = row.get("question", "result")
        print(
            f"  {mark} {row['requirement']}.{row['case']}  given {row['given']}  {what}: "
            f"expected {row['expected']}, observed {row['observed']}"
        )
    return {"PASSED": 0, "FAILED": 1, "UNRESOLVED": 2}[receipt["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
