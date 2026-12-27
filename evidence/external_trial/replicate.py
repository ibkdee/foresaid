"""Change one cell at a time in published forms, then compare the ODK validator with the expectations."""

import csv
import tempfile
from collections import Counter
from pathlib import Path

import yaml
from openpyxl import load_workbook

from foresaid.adapters import xlsform

HERE = Path(__file__).parent


def change(form, question, column, logic, out):
    book = load_workbook(HERE / "forms" / f"{form}.xlsx")
    sheet = book["survey"]
    head = [c.value for c in sheet[1]]
    rows = [
        r
        for r in range(2, sheet.max_row + 1)
        if sheet.cell(r, head.index("name") + 1).value == question
        and not str(sheet.cell(r, head.index("type") + 1).value).startswith("end")
    ]
    assert len(rows) == 1
    sheet.cell(rows[0], head.index(column) + 1).value = logic
    book.save(out)


def outcome(path, requirement):
    rows, _ = xlsform.run(path, [requirement])
    seen = {r["outcome"] for r in rows}
    return (
        "unsupported"
        if "unsupported" in seen
        else "contradicts the requirement" if "fail" in seen else "matches"
    )


def main():
    specs = {
        p.stem: {r["id"]: r for r in yaml.safe_load(p.read_text())["requirements"]}
        for p in HERE.glob("*.yaml")
    }
    results = []
    for form, requirements in specs.items():
        for rid, req in requirements.items():
            results.append(
                dict(
                    id=rid,
                    form=form,
                    type="as published",
                    validator="accepts",
                    expectations=outcome(HERE / "forms" / f"{form}.xlsx", req),
                )
            )
    with tempfile.TemporaryDirectory() as folder:
        for c in csv.DictReader((HERE / "changes.csv").open()):
            path = Path(folder) / f"{c['id']}.xlsx"
            change(c["form"], c["question"], c["column"], c["new_logic"], path)
            valid, _ = xlsform.compile_form(path, path.with_suffix(".xml"))
            results.append(
                dict(
                    id=c["id"],
                    form=c["form"],
                    type=c["type"],
                    validator="accepts" if valid else "rejects",
                    expectations=outcome(path, specs[c["form"]][c["requirement"]]),
                )
            )
    with (HERE / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
    for key, n in sorted(Counter((r["type"], r["validator"], r["expectations"]) for r in results).items()):
        print(n, *key, sep="  |  ")


if __name__ == "__main__":
    main()
