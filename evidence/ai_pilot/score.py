"""Score the tests by the rules in PROTOCOL.md."""
import csv, json, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from prepare import build
from surveys import SURVEYS
from foresaid.adapters import xlsform as x

def outcome(xml, types, t):
    try:
        return "pass" if x._observe(xml, types, t) == t["expect"] else "fail"
    except Exception:
        return "unusable"

def main(folder):
    faults = list(csv.DictReader((HERE / "faults.csv").open())); runs = list(csv.DictReader((HERE / "key.csv").open()))
    detail, summary = [], []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); xml = {}
        for form, s in SURVEYS.items():
            (tmp / f"{form}.xml").write_text(build(s))
        for i, f in enumerate(faults):
            (tmp / f"f{i}.xml").write_text(build(SURVEYS[f["form"]], {(f["question"], f["column"]): f["new"]}))
        for r in runs:
            types = {q[1]: q[0].split()[0] for q in SURVEYS[r["form"]]["questions"]}
            tests = json.loads((Path(folder) / f"{r['run']}.json").read_text())
            over = max(0, len(tests) - 45); tests = tests[:45]
            base = [outcome(tmp / f"{r['form']}.xml", types, t) for t in tests]
            n = 0
            for i, f in enumerate(faults):
                if f["form"] != r["form"]: continue
                want = ("visible", "hidden") if f["column"] == "relevant" else ("accepted", "refused")
                hit = any(b == "pass" and t["question"] == f["question"] and t["expect"] in want
                          and outcome(tmp / f"f{i}.xml", types, t) == "fail" for t, b in zip(tests, base))
                n += hit; detail.append({**r, **f, "caught": int(hit)})
            summary.append({**r, "tests": len(tests), "over_limit": over, "caught": n, "faults": 8,
                            "false_alarms": base.count("fail"), "unusable": base.count("unusable")})
    for name, rows in (("detail.csv", detail), ("summary.csv", summary)):
        with (HERE / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    for keyf in (("condition",), ("condition", "model"), ("condition", "form")):
        agg = defaultdict(Counter)
        for s in summary:
            for m in ("caught", "faults", "tests", "false_alarms", "unusable", "over_limit"): agg[tuple(s[k] for k in keyf)][m] += s[m]
        for k, v in sorted(agg.items()): print(*k, dict(v))

if __name__ == "__main__":
    main(sys.argv[1])
