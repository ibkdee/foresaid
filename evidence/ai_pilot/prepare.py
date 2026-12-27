"""Build forms, pick faults with a fixed seed and write one input file per run under a neutral name."""

import csv, itertools, json, random, re, sys
from pathlib import Path
from openpyxl import Workbook

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "random_edits"))
from edits import edits
from surveys import SURVEYS
from foresaid.adapters import xlsform as x

ASK = """You are testing a survey form before it goes to the field. Write tests that check whether the form does what the survey intends.

{material}

Rules for the tests
- Two kinds of test. "visible" or "hidden": is the question asked, given earlier answers? "accepted" or "refused": is a particular answer allowed?
- "given" holds earlier answers. Include every earlier answer needed to reach the question, including those needed to reach the questions in "given".
- For "accepted" or "refused", the given answers must make the question visible, and "answer" holds the value being tried.
- At most 45 tests in total, at most 4 per rule.
- Integers are numbers. Choices are strings, exactly as listed.

Output: a JSON list and nothing else, for example
[{{"given": {{"a": "yes"}}, "question": "b", "expect": "visible"}}, {{"given": {{"a": "yes"}}, "question": "b", "answer": 5, "expect": "refused"}}]
"""


def workbook(s, path, changed=None):
    book = Workbook()
    sh = book.active
    sh.title = "survey"
    sh.append(("type", "name", "label", "relevant", "constraint"))
    for t, n, l, r, c in s["questions"]:
        r = (changed or {}).get((n, "relevant"), r)
        c = (changed or {}).get((n, "constraint"), c)
        sh.append((t, n, l, r, c))
    ch = book.create_sheet("choices")
    ch.append(("list_name", "name", "label"))
    for k, vs in s["choices"].items():
        for v in vs:
            ch.append((k, v, v))
    st = book.create_sheet("settings")
    st.append(("form_title", "form_id"))
    st.append(("t", "t"))
    book.save(path)


def build(s, changed=None):
    p = HERE / "_tmp.xlsx"
    workbook(s, p, changed)
    ok, log = x.compile_form(p, HERE / "_tmp.xml")
    text = (HERE / "_tmp.xml").read_text() if ok else None
    p.unlink()
    return text


def differs(s, name, kind, old, new):
    """Compare two expressions on a dense grid by direct evaluation."""

    def ev(e, env, dot):
        e = re.sub(r"\$\{(\w+)\}", lambda m: f"env[{m.group(1)!r}]", e)
        e = re.sub(r"(?<![\w.])\.(?!\w)", "dot", e)
        return bool(eval(re.sub(r"(?<![<>!=])=(?!=)", "==", e)))

    types = {q[1]: q[0] for q in s["questions"]}
    if kind == "constraint":
        return any(ev(old, {}, d) != ev(new, {}, d) for d in range(-5, 5100))
    names = sorted(set(re.findall(r"\$\{(\w+)\}", old + new)))
    dom = [
        s["choices"][types[n].split()[1]] if types[n].startswith("select") else range(0, 112) for n in names
    ]
    return any(
        ev(old, dict(zip(names, v)), 0) != ev(new, dict(zip(names, v)), 0) for v in itertools.product(*dom)
    )


def table(s, changed=None, logic=True):
    lines = ["type | name | label" + (" | relevant | constraint" if logic else "")]
    for t, n, l, r, c in s["questions"]:
        r = (changed or {}).get((n, "relevant"), r)
        c = (changed or {}).get((n, "constraint"), c)
        lines.append(" | ".join([t, n, l] + ([r or "", c or ""] if logic else [])))
    lines.append("\nChoice lists")
    lines += [f"{k}: {', '.join(v)}" for k, v in s["choices"].items()]
    return "\n".join(lines)


def main(inputs):
    rng = random.Random(20261227)
    faults, key = [], []
    for form, s in SURVEYS.items():
        assert build(s), form
        order = [q[1] for q in s["questions"]]
        types = {q[1]: q[0] for q in s["questions"]}
        cells = [
            (q[1], k, q[i]) for q in s["questions"] for k, i in (("relevant", 3), ("constraint", 4)) if q[i]
        ]
        rng.shuffle(cells)
        picked = {}
        for name, kind, old in cells:
            if len(picked) == 8:
                break
            opts = [
                (k, n)
                for k, n in edits(old, name, order, types)
                if not any(order.index(v) >= order.index(name) for v in re.findall(r"\$\{(\w+)\}", n))
                and differs(s, name, kind, old, n)
            ]
            if not opts:
                continue
            ek = rng.choice(sorted({k for k, _ in opts}))
            new = rng.choice([n for k, n in opts if k == ek])
            if not build(s, {(name, kind): new}):
                continue
            picked[(name, kind)] = new
            faults.append(dict(form=form, question=name, column=kind, edit=ek, old=old, new=new))
        assert len(picked) == 8 and build(s, picked)
        faulty = "The form (skip logic is in 'relevant', limits are in 'constraint')\n" + table(s, picked)
        brief = "The brief\n" + s["brief"]
        for cond, mat in (
            ("FORM", faulty),
            ("BOTH", brief + "\n\n" + faulty),
            ("BRIEF", brief + "\n\nThe questions\n" + table(s, logic=False)),
        ):
            for model in ("sonnet", "haiku"):
                key.append(dict(form=form, condition=cond, model=model, text=ASK.format(material=mat)))
    rng.shuffle(key)
    for i, k in enumerate(key, 1):
        k["run"] = f"r{i:02d}"
        (Path(inputs) / f"{k['run']}.md").write_text(k.pop("text"))
    for name, rows in (("faults.csv", faults), ("key.csv", key)):
        with (HERE / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    print(*(f"{k['run']}:{k['model']}" for k in key))


if __name__ == "__main__":
    main(sys.argv[1])
