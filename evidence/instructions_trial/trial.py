"""Does a published form accept the answers its own instructions tell the interviewer to give?

Reads every hint in the three published forms, never the logic. Three patterns are used, and every match is tested:
  "Enter a-b"         a and b should be accepted
  "Less than ... = 0" 0 should be accepted
  "Select top n"      n choices should be accepted

Each question is tested on a copy of the form with all skip logic removed, so that every question can be reached.
Questions whose limits depend on another answer are left out.
"""

import csv
import re
import tempfile
from pathlib import Path

import yaml
from openpyxl import load_workbook

from foresaid.adapters import xlsform

HERE = Path(__file__).parent
FORMS = HERE.parent / "external_trial" / "forms"
NAMES = ["ODK_whova_form", "ODK_socio-economic-survey-v20240515", "WHOVA2022_XLS_form_for_ODK"]


def expectations(path):
    book = load_workbook(path)
    sheet = book["survey"]
    head = [str(c.value or "").strip() for c in sheet[1]]
    hint = next(i for i, h in enumerate(head) if h == "hint" or h.startswith("hint::English"))
    label = next(i for i, h in enumerate(head) if h.startswith("label"))
    lists, ch = {}, [str(c.value or "").strip() for c in book["choices"][1]]
    for r in book["choices"].iter_rows(min_row=2, values_only=True):
        if r[0]:
            lists.setdefault(str(r[0]).strip(), []).append(str(r[ch.index("name")]))
    for r in sheet.iter_rows(min_row=2, values_only=True):
        kind, name, text = str(r[head.index("type")] or ""), r[head.index("name")], str(r[hint] or "")
        answers = {}
        if kind == "integer":
            for a, b in re.findall(r"Enter (\d+)\s*-\s*(\d+)", text):
                answers.update({int(a): "accepted", int(b): "accepted"})
            if re.search(r"[Ll]ess than [^.;]*?=\s*[\"“]?0", text):
                answers[0] = "accepted"
        elif kind.startswith("select_multiple"):
            for n in re.findall(r"Select top (\d+)", text):
                answers[tuple(lists[kind.split()[1]][: int(n)])] = "accepted"
        if "${" in str(r[head.index("constraint")] or ""):
            continue
        if answers:
            yield dict(
                id=str(name),
                text=str(r[label]).strip(),
                source=f"On-screen instruction: {text.strip()}",
                cases=[
                    dict(question=str(name), answer=list(a) if isinstance(a, tuple) else a, expect=e)
                    for a, e in answers.items()
                ],
            )


def opened(path, out):
    """A copy of the form in which every question is asked."""
    book = load_workbook(path)
    sheet = book["survey"]
    col = [str(c.value or "").strip() for c in sheet[1]].index("relevant") + 1
    for r in range(2, sheet.max_row + 1):
        sheet.cell(r, col).value = None
    book.save(out)
    return out


def main(names=NAMES, folder=FORMS, results="results.csv"):
    out = []
    for form in names:
        path = folder / f"{form}.xlsx"
        reqs = list(expectations(path))
        (HERE / f"{form}.yaml").write_text(
            yaml.safe_dump(
                dict(title=f"{form}: what the instructions say", kind="xlsform", requirements=reqs),
                sort_keys=False,
                allow_unicode=True,
                width=110,
            )
        )
        with tempfile.TemporaryDirectory() as temp:
            rows, _ = xlsform.run(opened(path, Path(temp) / "open.xlsx"), reqs)
        about = {r["id"]: r for r in reqs}
        for r in rows:
            q = about[r["requirement"]]
            out.append(
                dict(
                    form=form,
                    question=r["question"],
                    label=q["text"],
                    instruction=q["source"][23:].strip(),
                    answer=(
                        r["answer"] if not isinstance(r["answer"], list) else f"{len(r['answer'])} choices"
                    ),
                    instruction_says=r["expected"],
                    form_does=r["observed"],
                    outcome=r["outcome"],
                )
            )
    with (HERE / results).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out[0])
        w.writeheader()
        w.writerows(out)
    q = {(r["form"], r["question"]) for r in out}
    bad = {(r["form"], r["question"]) for r in out if r["outcome"] == "fail"}
    un = {(r["form"], r["question"]) for r in out if r["outcome"] == "unsupported"}
    for form in names:
        print(
            form,
            "| questions",
            sum(f == form for f, _ in q),
            "| contradicted",
            sum(f == form for f, _ in bad),
            "| unsupported",
            sum(f == form for f, _ in un),
        )
    for r in out:
        if r["outcome"] != "pass":
            print(r)


if __name__ == "__main__":
    main()
