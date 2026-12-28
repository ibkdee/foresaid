"""Recompute the figures quoted in the project narrative from the recorded trial results."""

import csv
import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent.parent


def rows(path):
    with (EVIDENCE / path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def who(release, column):
    return next(r[column] for r in rows("who_releases/results.csv") if r["release"] == release)


def pilot(condition, column):
    runs = [r for r in rows("ai_pilot/summary.csv") if r["condition"] == condition]
    return sum(int(r[column]) for r in runs)


def quix(suite, runner):
    data = json.loads((EVIDENCE / "external_transfer/quix/summary.json").read_text())
    return next(d for d in data if (d["suite"], d["runner"]) == (suite, runner))


def quix_pairs():
    seen = {}
    for r in rows("external_transfer/quix/results.csv"):
        seen.setdefault((r["name"], r["suite"], r["index"], r["version"]), {})[r["runner"]] = r["outcome"]
    return [p for p in seen.values() if len(p) == 2]


def instructions():
    return rows("instructions_trial/results.csv")


def questions(only_failing=False):
    return len({(r["form"], r["question"]) for r in instructions() if r["outcome"] == "fail" or not only_failing})


def answer(question, value):
    return next(r["form_does"] for r in instructions() if r["question"] == question and r["answer"] == value)


def edits():
    return [r for r in rows("random_edits/expectation_results.csv") if r["meaning"] == "changed"]


FIGURES = {
    "who releases accepted by the validator": lambda: sum(r["validator"] == "accepts" for r in rows("who_releases/results.csv")),
    "pain question reached, April 2022": lambda: int(who("April 2022", "of_these_asked_about_pain")),
    "pain question reached, August 2023": lambda: int(who("August 2023", "of_these_asked_about_pain")),
    "pain question reached, September 2026": lambda: int(who("September 2026", "of_these_asked_about_pain")),
    "pain rule in November 2026": lambda: who("November 2026", "M1"),
    "fainting question reached, September 2026": lambda: int(who("September 2026", "of_these_asked_about_fainting")),
    "fainting rule in November 2026": lambda: who("November 2026", "M2"),
    "questions with instructions tested": lambda: questions(),
    "questions refusing their own instruction": lambda: questions(True),
    "WHO 2022, 60 months of difficult breathing": lambda: answer("Id10162", "60"),
    "WHO 2022, 0 days of abdominal pain": lambda: answer("Id10197_a", "0"),
    "ODK survey, 4 reasons for not seeking care": lambda: answer("reasonForNoHealthVisit", "4 choices"),
    "random changes made": lambda: len(rows("random_edits/validator_results.csv")),
    "random changes accepted by the validator": lambda: sum(r["validator"] == "accepts" for r in rows("random_edits/validator_results.csv")),
    "behaviour-changing edits": lambda: len(edits()),
    "behaviour-changing edits flagged": lambda: sum(r["expectations"] == "flagged" for r in edits()),
    "planted faults": lambda: len(rows("ai_pilot/faults.csv")),
    "caught from the faulty form": lambda: pilot("FORM", "caught"),
    "caught with form and brief": lambda: pilot("BOTH", "caught"),
    "caught from the brief": lambda: pilot("BRIEF", "caught"),
    "incorrect tests from the faulty form": lambda: pilot("FORM", "false_alarms"),
    "incorrect tests with form and brief": lambda: pilot("BOTH", "false_alarms"),
    "incorrect tests from the brief": lambda: pilot("BRIEF", "false_alarms"),
    "unusable tests from the faulty form": lambda: pilot("FORM", "unusable"),
    "tests from the faulty form": lambda: pilot("FORM", "tests"),
    "tests with form and brief": lambda: pilot("BOTH", "tests"),
    "tests from the brief": lambda: pilot("BRIEF", "tests"),
    "fainting rule in April 2022": lambda: who("April 2022", "M2"),
    "fainting rule in August 2023": lambda: who("August 2023", "M2"),
    "skip rules changed, August 2023": lambda: len(who("August 2023", "skip_rules_changed_since_last").split()),
    "skip rules changed, September 2026": lambda: len(who("September 2026", "skip_rules_changed_since_last").split()),
    "skip rules changed, November 2026": lambda: len(who("November 2026", "skip_rules_changed_since_last").split()),
    "QuixBugs comparisons": lambda: len(quix_pairs()),
    "QuixBugs disagreements": lambda: sum(p["ordinary"] != p["foresaid"] for p in quix_pairs()),
    "QuixBugs bugs found by published tests": lambda: quix("published_full", "ordinary")["detected"],
}


def figure(name):
    return FIGURES[name]()
