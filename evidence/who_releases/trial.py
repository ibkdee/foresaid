"""Check four releases of the 2022 WHO Verbal Autopsy form against its own written guidance.

The guidance for Id10304 says why sharp abdominal pain in the first three months of pregnancy matters.
Two expectations follow from it:
  M1  a woman recorded as pregnant and not yet in labour when she died is asked about that pain
  M2  a woman who had that pain is asked whether she fainted
Walk the reachable choices of the selected maternal questions for a fixed 30-year-old female profile without injury. This is not a whole-interview simulation.
"""

import csv
import hashlib
import tempfile
import urllib.request
from pathlib import Path

from openpyxl import load_workbook

from foresaid.adapters import xlsform

HERE = Path(__file__).parent
FILE = "WHOVA2022_XLS_form_for_ODK.xlsx"
RELEASES = [
    ("April 2022", "10e728a923b9298a86bc70370b9f5be9dc2f38ef"),
    ("August 2023", "aeba54d47b4edd02e0a5c572eee6355c12af2fc1"),
    ("September 2026", "00fa5ad489c4b416d26ceb54e529ee616fb08211"),
    ("November 2026", "3eb71a0cac7eb17ea571cf1b5b428d3b53b194b8"),
]
SHA256 = {'10e728a': '6cb916ebc228a9b665e6c1ab9b76014c703448697377c5e83673609c002892e8', 'aeba54d': 'be1100125cc4cb0665b97fbddd625315a072537e609d8b54a4a929f42f359293', '00fa5ad': '3aa99ca0014f0ab514669e6d857c0527a223af0356086fa4168f80072f1cd923', '3eb71a0': '9ec1f11c8f6050647f67228155703194457b365c546679570db0d767aa8ea301'}
WOMAN = {
    "Id10013": "yes",
    "Id10019": "female",
    "Id10020": "no",
    "Id10022": "no",
    "age_group": "adult",
    "age_adult": 30,
    "Id10077": "no",
}
PREGNANT, PAIN, FAINTED = "Id10305", "Id10304", "Id10304_a"
MATERNAL = ["Id10296", "Id10299", PREGNANT, "Id10312", "Id10313", "Id10314", "Id10306", "Id10334", "Id10308"]
MATERNAL += ["Id10310", PAIN, FAINTED]


def fetch(commit):
    path = HERE / "forms" / f"{commit[:7]}.xlsx"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        url = f"https://raw.githubusercontent.com/SwissTPH/WHO-VA/{commit}/{FILE}"
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[commit[:7]]:
        raise ValueError(f"Workbook checksum mismatch: {path}")
    return path


def logic(path):
    sheet = load_workbook(path)["survey"]
    head = [str(c.value or "").strip() for c in sheet[1]]
    name, rule = head.index("name"), head.index("relevant")
    return {r[name]: r[rule] for r in sheet.iter_rows(min_row=2, values_only=True) if r[name]}


def walk(xml, types, order, options):
    """Enumerate the release-specific offered choices in form order."""
    form, find = xlsform._open(xml)
    nodes = {q: find(q) for q in [*WOMAN, *order]}

    def put(q, answer):
        form.setValue(None if answer is None else xlsform._value(types[q], answer), nodes[q].getRef(), True)

    for q, answer in WOMAN.items():
        put(q, answer)
    seen = {"pregnant": 0, "pregnant_asked_pain": 0, "pain": 0, "pain_asked_fainted": 0}

    def step(i, path):
        if i == len(order):
            if path.get(PREGNANT) == "yes":
                seen["pregnant"] += 1
                seen["pregnant_asked_pain"] += PAIN in path
            if path.get(PAIN) == "yes":
                seen["pain"] += 1
                seen["pain_asked_fainted"] += FAINTED in path
            return
        q = order[i]
        if not nodes[q].isRelevant():
            return step(i + 1, path)
        for answer in options[q]:
            put(q, answer)
            step(i + 1, {**path, q: answer})
            put(q, None)

    step(0, {})
    return seen


def main():
    rows, before = [], None
    with tempfile.TemporaryDirectory() as folder:
        for label, commit in RELEASES:
            path = fetch(commit)
            xml = Path(folder) / f"{commit[:7]}.xml"
            valid, _ = xlsform.compile_form(path, xml)
            now = logic(path)
            order = [q for q in now if q in MATERNAL]
            changed = sorted(q for q in now if before and before.get(q) != now[q])
            book = load_workbook(path, read_only=True, data_only=True)
            cs = book["choices"].values
            hc = list(next(cs)); lists = {}
            for row in cs:
                if row[hc.index("list_name")] is not None:
                    lists.setdefault(row[hc.index("list_name")], []).append(row[hc.index("name")])
            ss = book["survey"].values; hs = list(next(ss))
            options = {row[hs.index("name")]: lists[str(row[hs.index("type")]).split()[1]] for row in ss if row[hs.index("name")] in order}
            # Outcome is visibility of final node, not its choice, so count once.
            options[FAINTED] = options[FAINTED][:1]
            book.close()
            n = walk(xml, xlsform._types(path), order, options)
            rows.append(
                {
                    "release": label,
                    "commit": commit[:7],
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "validator": "accepts" if valid else "rejects",
                    "skip_rules_changed_since_last": " ".join(changed) if before else "first release",
                    "routes_pregnant_not_in_labour": n["pregnant"],
                    "of_these_asked_about_pain": n["pregnant_asked_pain"],
                    "M1": "pass" if n["pregnant_asked_pain"] == n["pregnant"] else "FAIL",
                    "routes_reporting_pain": n["pain"],
                    "of_these_asked_about_fainting": n["pain_asked_fainted"],
                    "M2": "pass" if n["pain_asked_fainted"] == n["pain"] else "FAIL",
                }
            )
            before = now
            print(*rows[-1].values(), sep=" | ")
    with (HERE / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
