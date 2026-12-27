"""Run expectations against a Python function, given as path/to/file.py::function."""

import importlib.util
import math
import platform


def run(target, requirements):
    path, _, name = str(target).partition("::")
    try:
        if not name:
            raise ValueError("missing function selector")
        spec = importlib.util.spec_from_file_location("foresaid_target", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        function = getattr(module, name)
        if not callable(function):
            raise TypeError("target is not callable")
    except Exception as error:
        return [
            {
                "requirement": r["id"],
                "case": i,
                "given": c.get("given", {}),
                "expected": c["expect"],
                "observed": None,
                "outcome": "unsupported",
                "reason": type(error).__name__,
            }
            for r in requirements
            for i, c in enumerate(r["cases"], 1)
        ], f"Python {platform.python_version()}"
    rows = []
    for r in requirements:
        for i, case in enumerate(r["cases"], 1):
            given, expected = case.get("given", {}), case["expect"]
            try:
                seen = function(**given)
            except Exception as error:  # the target's own refusal is an observation
                seen = f"raises {type(error).__name__}"
            if isinstance(expected, float) or isinstance(seen, float):
                try:
                    ok = math.isclose(float(expected), float(seen), rel_tol=case.get("tolerance", 1e-9))
                except (TypeError, ValueError):
                    ok = False
            else:
                ok = expected == seen
            rows.append(
                {
                    "requirement": r["id"],
                    "case": i,
                    "given": given,
                    "expected": expected,
                    "observed": seen,
                    "outcome": "pass" if ok else "fail",
                }
            )
    return rows, f"Python {platform.python_version()}"
