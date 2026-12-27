"""Give every logic cell of the 2016 WHO Verbal Autopsy form one random edit and ask the ODK validator."""

import csv
import random
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from openpyxl import load_workbook

from edits import edits
from foresaid.adapters.xlsform import compile_form

HERE = Path(__file__).parent
FORM = HERE.parent / "external_trial" / "forms" / "ODK_whova_form.xlsx"


def main():
    book = load_workbook(FORM)
    sheet = book["survey"]
    head = [c.value for c in sheet[1]]
    col = {k: head.index(k) + 1 for k in ("type", "name", "relevant", "constraint")}
    rows = [
        r
        for r in range(2, sheet.max_row + 1)
        if sheet.cell(r, col["name"]).value and sheet.cell(r, col["type"]).value
    ]
    asked = [
        r for r in rows if not str(sheet.cell(r, col["type"]).value).startswith(("begin", "end", "note"))
    ]
    order = [sheet.cell(r, col["name"]).value for r in asked]
    types = {sheet.cell(r, col["name"]).value: str(sheet.cell(r, col["type"]).value).strip() for r in asked}
    rng = random.Random(2026)
    plan, uneditable = [], 0
    for r in rows:
        for kind in ("relevant", "constraint"):
            cell = sheet.cell(r, col[kind])
            if cell.value is None:
                continue
            options = edits(cell.value, sheet.cell(r, col["name"]).value, order, types)
            if not options:
                uneditable += 1
                continue
            edit = rng.choice(sorted({k for k, _ in options}))
            plan.append((r, kind, edit, cell.value, rng.choice([x for k, x in options if k == edit])))
    results = []
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(2) as pool:
        jobs = []
        for n, (r, kind, edit, old, new) in enumerate(plan):
            path = Path(folder) / f"{n}.xlsx"
            sheet.cell(r, col[kind]).value = new
            book.save(path)
            sheet.cell(r, col[kind]).value = old
            jobs.append((r, kind, edit, old, new, pool.submit(compile_form, path, path.with_suffix(".xml"))))
        for r, kind, edit, old, new, job in jobs:
            valid, log = job.result()
            results.append(
                dict(
                    row=r,
                    question=sheet.cell(r, col["name"]).value,
                    column=kind,
                    edit=edit,
                    old=old,
                    new=new,
                    validator="accepts" if valid else "rejects",
                    message="" if valid else log.strip()[-160:],
                )
            )
    with (HERE / "validator_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
    print("cells edited", len(results), "| cells with nothing to edit", uneditable)
    for key, n in sorted(Counter((x["edit"], x["validator"]) for x in results).items()):
        print(n, *key, sep=" | ")
    print("accepted", sum(x["validator"] == "accepts" for x in results), "of", len(results))


if __name__ == "__main__":
    main()
