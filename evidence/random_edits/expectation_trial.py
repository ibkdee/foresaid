"""Apply every mechanical edit to the 11 logic cells that already had expectations, and count what those catch.

The expectations were fixed before these edits were generated. An edit counts as a change of meaning when the
edited cell behaves differently from the published one for at least one answer in a dense grid.
"""

import csv
import itertools
import re
import tempfile
from collections import Counter
from pathlib import Path

import yaml
from openpyxl import load_workbook

from edits import edits
from foresaid.adapters import xlsform as x

HERE = Path(__file__).parent
TRIAL = HERE.parent / "external_trial"


def behaviour(xml, types, choices, question, column, context, names):
    form, find = x._open(xml)
    target = find(question)
    for k, v in context.items():
        form.setValue(x._value(types[k], v), find(k).getRef(), True)
    if column == "constraint":
        if types[question] == "select_multiple":
            grid = [choices[question][:n] for n in range(1, len(choices[question]) + 1)]
        else:
            grid = range(-5, 131)
        return [bool(form.evaluateConstraint(target.getRef(), x._value(types[question], g))) for g in grid]
    seen = []
    for combo in itertools.product(*[choices[n] for n in names]):
        for n, v in zip(names, combo):
            form.setValue(x._value(types[n], v), find(n).getRef(), True)
        seen.append(bool(target.isRelevant()))
    return seen


def main():
    results = []
    for spec in sorted(TRIAL.glob("*.yaml")):
        source = TRIAL / "forms" / f"{spec.stem}.xlsx"
        book = load_workbook(source)
        sheet = book["survey"]
        head = [c.value for c in sheet[1]]
        name_col, type_col = head.index("name") + 1, head.index("type") + 1
        rows = {}
        for r in range(2, sheet.max_row + 1):
            n, t = sheet.cell(r, name_col).value, str(sheet.cell(r, type_col).value or "")
            if n and t and not t.startswith("end"):
                rows[n] = (r, t.strip())
        order = [n for n, (_, t) in rows.items() if not t.startswith(("begin", "note"))]
        full = {n: t for n, (_, t) in rows.items()}
        lists = {}
        cs = book["choices"]
        ch = [c.value for c in cs[1]]
        li = next(i for i, h in enumerate(ch) if h in ("list_name", "list name"))
        for row in cs.iter_rows(min_row=2, values_only=True):
            if row[li]:
                lists.setdefault(str(row[li]).strip(), []).append(str(row[ch.index("name")]))
        choices = {
            n: lists.get(t.split()[1])
            for n, t in full.items()
            if t.startswith("select") and len(t.split()) > 1
        }
        types = x._types(source)
        for req in yaml.safe_load(spec.read_text())["requirements"]:
            if req["id"] in ("P02", "P03"):
                continue  # the engine does not support this form's lookup function
            case = req["cases"][0]
            question = case["question"]
            column = "relevant" if case["expect"] in ("visible", "hidden") else "constraint"
            cell = sheet.cell(rows[question][0], head.index(column) + 1)
            old = cell.value
            context = {} if column == "relevant" else case.get("given", {})
            for kind, new in sorted(set(edits(old, question, order, full))):
                with tempfile.TemporaryDirectory() as folder:
                    paths = {}
                    for label, logic in (("old", old), ("new", new)):
                        cell.value = logic
                        paths[label] = Path(folder) / f"{label}.xlsx"
                        book.save(paths[label])
                    cell.value = old
                    valid = {k: x.compile_form(p, p.with_suffix(".xml"))[0] for k, p in paths.items()}
                    row = dict(
                        requirement=req["id"],
                        question=question,
                        column=column,
                        edit=kind,
                        old=old,
                        new=new,
                        validator="accepts" if valid["new"] else "rejects",
                    )
                    if valid["new"]:
                        names = sorted(set(re.findall(r"\$\{([^}]+)\}", f"{old} {new}")))
                        a, b = (
                            behaviour(
                                paths[k].with_suffix(".xml"), types, choices, question, column, context, names
                            )
                            for k in ("old", "new")
                        )
                        row["meaning"] = "changed" if a != b else "same on the grid"
                        got, _ = x.run(paths["new"], [req])
                        seen = {g["outcome"] for g in got}
                        row["expectations"] = (
                            "unsupported"
                            if "unsupported" in seen
                            else "flagged" if "fail" in seen else "missed"
                        )
                    results.append(row)
    fields = [
        "requirement",
        "question",
        "column",
        "edit",
        "old",
        "new",
        "validator",
        "meaning",
        "expectations",
    ]
    with (HERE / "expectation_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(results)
    for key, n in sorted(
        Counter((r["validator"], r.get("meaning"), r.get("expectations")) for r in results).items(), key=str
    ):
        print(n, *key, sep=" | ")
    for r in results:
        if r.get("expectations") != "flagged":
            print(r)


if __name__ == "__main__":
    main()
