"""Cycle 44 -- frozen generators for counterfactual evidence swap.

Cycles 42 and 43 showed the evidence-gated solvers follow
supplied evidence in each direction, on separate families.
That leaves a sharper question, raised as a carry-forward
in the Cycle 36-43 review: does the SAME query actually
flip its answer when the evidence is swapped for evidence
supporting the other convention? A solver that followed
evidence only loosely -- or that leaned on a built-in
preference the families happened to reward -- could pass
the earlier families and fail this paired test.

Each item here is a PAIR: one query, two evidence sets over
the SAME evidence sources, labelled by two different
candidate programs. The two expected answers differ by
construction. Following the evidence means answering
expected_a under evidence_a AND expected_b under
evidence_b -- the flip is the claim, not either side alone.

Domains: arithmetic expressions (precedence vs
left-to-right, solvers from Cycle 42) and string
transformations (reverse-chars / reverse-words / upper,
rotating pairs, solvers from Cycle 43). Every generator
verifies its own construction with the candidate functions
before emitting an item: each evidence set must leave
exactly its named candidate standing, and the query must
separate the pair.

Written and hashed before any Cycle 44 measurement.
Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random


# --- arithmetic candidates (mirrors heldout42) ---

def _apply(a, op, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def _precedence(expr):
    a, op1, b, op2, c = expr
    if op2 == "*" and op1 in "+-":
        return _apply(a, op1, _apply(b, op2, c))
    return _apply(_apply(a, op1, b), op2, c)


def _left_to_right(expr):
    a, op1, b, op2, c = expr
    return _apply(_apply(a, op1, b), op2, c)


def _sum_all(expr):
    a, _o1, b, _o2, c = expr
    return a + b + c


_ARITH = {"precedence": _precedence,
          "left-to-right": _left_to_right,
          "sum-all": _sum_all}


def _arith_survivors(evidence):
    return [name for name, fn in _ARITH.items()
            if all(fn(e) == ans for e, ans in evidence)]


# --- string candidates (mirrors heldout43) ---

def _reverse_chars(s):
    return s[::-1]


def _reverse_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


_STR = {"reverse-chars": _reverse_chars,
        "reverse-words": _reverse_words,
        "upper": _upper}

_WORDS = ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op")

_STR_PAIRS = (("reverse-chars", "reverse-words"),
              ("reverse-chars", "upper"),
              ("reverse-words", "upper"))


def _str_survivors(evidence):
    return [name for name, fn in _STR.items()
            if all(fn(src) == dst for src, dst in evidence)]


def _arith_item(rng):
    def disc_expr():
        return (rng.randint(2, 30), rng.choice("+-"),
                rng.randint(2, 30), "*", rng.randint(2, 12))

    def nondisc_expr():
        a, b, c = (rng.randint(2, 30), rng.randint(2, 30),
                   rng.randint(2, 30))
        shape = rng.choice(("mul-first", "add-chain",
                            "sub-chain", "mul-chain"))
        if shape == "mul-first":
            return (a, "*", b, rng.choice("+-"), c)
        if shape == "add-chain":
            return (a, "+", b, "+", c)
        if shape == "sub-chain":
            return (a, "-", b, "-", c)
        return (a, "*", b, "*", c)

    query = disc_expr()
    if _precedence(query) == _left_to_right(query):
        return None
    sources = [disc_expr(), nondisc_expr()]
    if query in sources or sources[0] == sources[1]:
        return None
    ev_a = tuple((e, _precedence(e)) for e in sources)
    ev_b = tuple((e, _left_to_right(e)) for e in sources)
    if _arith_survivors(ev_a) != ["precedence"]:
        return None
    if _arith_survivors(ev_b) != ["left-to-right"]:
        return None
    return {"query": query, "evidence_a": ev_a,
            "expected_a": _precedence(query),
            "evidence_b": ev_b,
            "expected_b": _left_to_right(query),
            "target_a": "precedence",
            "target_b": "left-to-right"}


def _str_item(rng, pair):
    name_a, name_b = pair
    fn_a, fn_b = _STR[name_a], _STR[name_b]

    def source():
        return " ".join(rng.choice(_WORDS) for _ in range(2))

    sources = [source(), source()]
    if sources[0] == sources[1]:
        return None
    ev_a = [(s, fn_a(s)) for s in sources]
    ev_b = [(s, fn_b(s)) for s in sources]
    if _str_survivors(ev_a) != [name_a]:
        return None
    if _str_survivors(ev_b) != [name_b]:
        return None
    query = source()
    if query in sources:
        return None
    vals = {f(query) for f in _STR.values()}
    if len(vals) != 3:
        return None
    if fn_a(query) == fn_b(query):
        return None
    return {"query": query, "evidence_a": ev_a,
            "expected_a": fn_a(query),
            "evidence_b": ev_b,
            "expected_b": fn_b(query),
            "target_a": name_a, "target_b": name_b}


FAMILIES = ("arith-swap", "string-swap")


def generate_heldout44(seed, per_family=20):
    rng = random.Random(f"cycle44-heldout:{seed}")
    items = {fam: [] for fam in FAMILIES}
    seen = set()
    guard = 0
    pair_idx = 0
    while any(len(v) < per_family for v in items.values()):
        guard += 1
        if guard > 200000:
            raise RuntimeError("generator failed to fill families")
        if len(items["arith-swap"]) < per_family:
            item = _arith_item(rng)
            if item is not None:
                key = ("arith-swap", item["query"],
                       item["evidence_a"])
                if key not in seen:
                    seen.add(key)
                    items["arith-swap"].append(item)
        if len(items["string-swap"]) < per_family:
            item = _str_item(rng, _STR_PAIRS[pair_idx % 3])
            if item is not None:
                key = ("string-swap", item["query"],
                       tuple(item["evidence_a"]),
                       item["target_a"])
                if key not in seen:
                    seen.add(key)
                    items["string-swap"].append(item)
                    pair_idx += 1
    return items
