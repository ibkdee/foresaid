"""Run expectations against an XLSForm on JavaRosa, the engine inside ODK Collect.

A case sets some answers and then checks one question. `expect` is one of:
  visible / hidden       is the question asked?
  accepted / refused     is `answer` allowed by the question's constraint?
Direct checks on the form's logic, not a simulated interview.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import jpype
import openpyxl
import pyxform

JAR = next(Path(pyxform.__file__).parent.rglob("ODK_Validate.jar"))
DATA = "org.javarosa.core.model.data."


def _java():
    if not jpype.isJVMStarted():
        jpype.startJVM(classpath=[str(JAR)])
        jpype.JClass("org.javarosa.core.services.PropertyManager").setPropertyManager(
            jpype.JClass("org.opendatakit.validate.StubPropertyManager")()
        )
    return jpype.JClass


def compile_form(xlsx, out):
    """Compile and run the standard ODK validator. Returns (valid, log)."""
    done = subprocess.run(
        [sys.executable, "-m", "pyxform.xls2xform", str(xlsx), str(out), "--odk_validate"],
        capture_output=True,
        text=True,
    )
    return done.returncode == 0, done.stdout + done.stderr


def _types(xlsx):
    sheet = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)["survey"]
    rows = sheet.iter_rows(values_only=True)
    head = [str(h).strip() if h else "" for h in next(rows)]
    t, n = head.index("type"), head.index("name")
    return {str(r[n]): str(r[t]).split()[0] for r in rows if r[t] and r[n]}


def _value(kind, v):
    J = _java()
    if kind == "integer":
        return J(DATA + "IntegerData")(J("java.lang.Integer")(int(v)))
    if kind == "decimal":
        return J(DATA + "DecimalData")(J("java.lang.Double")(float(v)))
    if kind == "select_one":
        return J(DATA + "SelectOneData")(J(DATA + "helper.Selection")(str(v)))
    if kind == "select_multiple":
        chosen = J("java.util.ArrayList")()
        for item in v:
            chosen.add(J(DATA + "helper.Selection")(str(item)))
        return J(DATA + "SelectMultiData")(chosen)
    if kind == "text":
        return J(DATA + "StringData")(str(v))
    raise NotImplementedError(f"question type '{kind}' is not supported yet")


def _open(xml):
    J = _java()
    stream = J("java.io.FileInputStream")(str(xml))
    try:
        form = J("org.javarosa.xform.util.XFormUtils").getFormFromInputStream(stream)
    finally:
        stream.close()
    form.initialize(True, J("org.javarosa.core.model.instance.InstanceInitializationFactory")())
    nodes = {}

    def walk(node):
        nodes.setdefault(str(node.getName()), []).append(node)
        for i in range(node.getNumChildren()):
            walk(node.getChildAt(i))

    walk(form.getMainInstance().getRoot())

    def find(name):
        hits = [n for n in nodes.get(name, []) if "@template" not in str(n.getRef())]
        if len(hits) != 1:
            raise LookupError(f"question '{name}' found {len(hits)} times")
        return hits[0]

    return form, find


def _observe(xml, types, case):
    form, find = _open(xml)
    for name, answer in case.get("given", {}).items():
        form.setValue(_value(types.get(name), answer), find(name).getRef(), True)
    question = find(case["question"])
    if case["expect"] in ("visible", "hidden"):
        return "visible" if question.isRelevant() else "hidden"
    if case["expect"] in ("accepted", "refused"):
        if not question.isRelevant():  # a hidden question refuses everything, which would mislead
            raise LookupError(f"question '{case['question']}' is hidden under the given answers")
        ok = form.evaluateConstraint(question.getRef(), _value(types.get(case["question"]), case["answer"]))
        return "accepted" if ok else "refused"
    raise ValueError(f"unknown expectation '{case['expect']}'")


def run(target, requirements):
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        xml = Path(folder) / "form.xml"
        valid, log = compile_form(target, xml)
        types = _types(target) if valid else {}
        for r in requirements:
            for i, case in enumerate(r["cases"], 1):
                row = {
                    "requirement": r["id"],
                    "case": i,
                    "given": case.get("given", {}),
                    "question": case["question"],
                    "expected": case["expect"],
                }
                if "answer" in case:
                    row["answer"] = case["answer"]
                try:
                    if not valid:
                        raise RuntimeError("the form does not compile: " + log.strip()[-200:])
                    row["observed"] = _observe(xml, types, case)
                    row["outcome"] = "pass" if row["observed"] == case["expect"] else "fail"
                except Exception as error:  # an engine gap is reported, never counted as a pass
                    row.update(observed=None, outcome="unsupported", reason=str(error)[:200])
                rows.append(row)
    return rows, f"JavaRosa in ODK Validate, pyxform {pyxform.__version__}"
