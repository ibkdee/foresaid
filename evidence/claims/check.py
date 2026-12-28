"""Check every figure quoted in the project narrative.

    python evidence/claims/check.py            compare the narrative with the recorded results
    python evidence/claims/check.py --rerun    run every trial again first (about 15 minutes)

Exits with an error if any figure differs.
"""

import os
import subprocess
import sys
from pathlib import Path

import yaml

from foresaid.adapters import python_function as adapter

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent
TRIALS = [
    ["external_trial/fetch.py"],
    ["who_releases/trial.py"],
    ["instructions_trial/trial.py"],
    ["random_edits/validator_trial.py"],
    ["random_edits/expectation_trial.py"],
    ["ai_pilot/score.py", str(EVIDENCE / "ai_pilot" / "outputs")],
    ["external_transfer/fetch.py"],
    ["external_transfer/quix/run.py"],
]


def main():
    if "--rerun" in sys.argv:
        for script, *arguments in TRIALS:
            print("running", script, flush=True)
            subprocess.run([sys.executable, str(EVIDENCE / script), *arguments], check=True, stdout=subprocess.DEVNULL)
    requirements = yaml.safe_load((HERE / "expectations.yaml").read_text(encoding="utf-8"))["requirements"]
    results, _ = adapter.run(f"{HERE / 'figures.py'}::figure", requirements)
    bad = {r["requirement"] for r in results if r["outcome"] != "pass"}
    lines = ["| | Statement in the narrative | Figures | Result |", "|---|---|---|---|"]
    for r in requirements:
        seen = ", ".join(str(x["observed"]) for x in results if x["requirement"] == r["id"])
        lines.append(f"| {r['id']} | {r['text']} | {seen} | {'DIFFERS' if r['id'] in bad else 'matches'} |")
    lines.append(f"\n{sum(x['outcome'] == 'pass' for x in results)} of {len(results)} figures match.")
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Figures in the project narrative\n\n" + "\n".join(lines) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
