"""Mechanical one-step edits to a form's logic. No edit is chosen by a person."""

import re

TOKEN = re.compile(
    r"""(\$\{[^}]+\}|'[^']*'|"[^"]*"|<=|>=|!=|<|>|=|\band\b|\bor\b|(?<![\w.\-])\d+(?![\w.\-]))"""
)
RELATION = {"<=": "<", "<": "<=", ">=": ">", ">": ">=", "=": "!=", "!=": "="}


def edits(logic, question, order, types):
    """Every (kind, new logic) one step away. `order` lists questions as they appear in the form."""
    parts = TOKEN.split(str(logic))
    out = []
    for i, t in enumerate(parts):

        def put(kind, new):
            out.append((kind, "".join(parts[:i] + [new] + parts[i + 1 :])))

        if t in RELATION:
            put("comparison", RELATION[t])
        elif t in ("and", "or"):
            put("and/or", "or" if t == "and" else "and")
        elif t in ("'yes'", "'no'"):
            put("answer", "'no'" if t == "'yes'" else "'yes'")
        elif t.isdigit():
            put("number", str(int(t) + 1))
            put("number", str(int(t) - 1))
        elif t.startswith("${"):
            name = t[2:-1]
            if name in order:
                at = order.index(name)
                near = [
                    q
                    for q in order[max(0, at - 5) : at + 6]
                    if q not in (name, question) and types[q] == types[name]
                ]
                if near:
                    put("wrong question", "${" + min(near, key=lambda q: abs(order.index(q) - at)) + "}")
    return out
