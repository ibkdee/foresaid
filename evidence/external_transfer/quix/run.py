"""Run pre-fixed tests with normal assertions and Foresaid 0.1.1. Unix only (per-call timeout)."""

import csv, hashlib, importlib.util, inspect, json, signal, sys, copy
from pathlib import Path
from collections import Counter
from foresaid.adapters import python_function

BASE = Path(__file__).resolve().parent
UP = BASE / "upstream"


def alarm(*_):
    raise TimeoutError("0.25 second CPU/wall safeguard")


signal.signal(signal.SIGALRM, alarm)


def load(path, name):
    spec = importlib.util.spec_from_file_location("target", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return getattr(m, name)


def ordinary(path, name, args, exp):
    fx = load(path, name)
    try:
        signal.setitimer(signal.ITIMER_REAL, 0.25)
        result = fx(*copy.deepcopy(args))
        assert result == exp
        return "pass", repr(result)
    except AssertionError:
        return "fail", repr(result)
    except Exception as e:
        return "fail", "raises " + type(e).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def foresaid(path, name, args, exp):
    fx = load(path, name)
    keys = list(inspect.signature(fx).parameters)
    assert len(args) == len(keys)
    case = {"given": dict(zip(keys, copy.deepcopy(args))), "expect": exp}
    try:
        signal.setitimer(signal.ITIMER_REAL, 0.25)
        rows, _ = python_function.run(str(path) + "::" + name, [{"id": "upstream", "cases": [case]}])
        row = rows[0]
        return row["outcome"], repr(row["observed"]) if row["observed"] is not None else "None"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def main():
    for f in json.loads((BASE / "sources.json").read_text()):
        data = (UP / f["path"]).read_bytes()
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == f["sha"]
    ai = json.loads((BASE / "ai_cases.json").read_text())
    rows = []
    for name, cases in ai.items():
        pub = [
            json.loads(line)
            for line in (UP / "json_testcases" / f"{name}.json").read_text().splitlines()
            if line.strip()
        ]
        n = min(5, len(pub))
        for suite, cases_ in [
            ("published_full", pub),
            ("published_matched", pub[:n]),
            ("ai_matched", cases[:n]),
            ("ai_full", cases),
        ]:
            for ix, (args, exp) in enumerate(cases_):
                if not isinstance(args, list):
                    args = [args]
                for ver, folder in [("correct", "correct_python_programs"), ("buggy", "python_programs")]:
                    path = UP / folder / f"{name}.py"
                    for runner, run in [("ordinary", ordinary), ("foresaid", foresaid)]:
                        outcome, observed = run(path, name, args, exp)
                        rows.append(
                            dict(
                                name=name,
                                suite=suite,
                                index=ix,
                                version=ver,
                                runner=runner,
                                outcome=outcome,
                                observed=observed,
                                expected=repr(exp),
                            )
                        )
    with (BASE / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    stats = []
    for suite in ["published_full", "published_matched", "ai_matched", "ai_full"]:
        for runner in ["ordinary", "foresaid"]:
            data = [r for r in rows if r["suite"] == suite and r["runner"] == runner]
            by = {(r["name"], r["index"], r["version"]): r for r in data}
            detections = {
                k[0]
                for k, r in by.items()
                if k[2] == "correct"
                and r["outcome"] == "pass"
                and by[(k[0], k[1], "buggy")]["outcome"] == "fail"
            }
            false = [r for r in data if r["version"] == "correct" and r["outcome"] == "fail"]
            timeouts = [r for r in data if "TimeoutError" in r["observed"]]
            stats.append(
                dict(
                    suite=suite,
                    runner=runner,
                    cases=len(data) // 2,
                    detected=len(detections),
                    programs=len(ai),
                    false_alarms=len(false),
                    unsupported=sum(r["outcome"] == "unsupported" for r in data),
                    timeouts=len(timeouts),
                    detected_names=sorted(detections),
                )
            )
    (BASE / "summary.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))
    # Exact case-level verdict parity.
    print(
        "case-level disagreements:",
        sum(
            1
            for r in rows
            if r["runner"] == "ordinary"
            and r["outcome"]
            != next(
                q["outcome"]
                for q in rows
                if all(r[k] == q[k] for k in ("name", "suite", "index", "version"))
                and q["runner"] == "foresaid"
            )
        ),
    )


if __name__ == "__main__":
    main()
