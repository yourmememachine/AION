"""Frozen generators for Cycle 42.

Cycle 35 left an open gap, recorded honestly there: on the
public expression episodes the precedence and left-to-right
programs coincide on every item, derivation abstained on
the tie, and every shifted arithmetic item -- the forms the
two candidates disagree on -- went unanswered. No amount of
re-reading the same public data can break that tie.

Cycle 42 asks the narrower question that CAN be answered:
if discriminating evidence arrives WITH the task (labelled
episodes supplied at task time, not mined from any held-out
set), can the system use it to pick the right convention --
in either direction -- and does it still abstain when the
evidence supplied does not discriminate?

Families:

- disc-precedence: the supplied episodes are consistent
  with exactly one candidate (precedence). Queries are
  discriminating forms; the expected value is the
  precedence value.
- disc-left-to-right: the supplied episodes are consistent
  with exactly one candidate (left-to-right). Queries are
  the same discriminating forms; the expected value is the
  left-to-right value. A solver that simply hard-codes the
  standard convention fails this family by construction.
- nondisc-disagree: the supplied episodes are all
  non-discriminating (every surviving candidate agrees on
  each of them) and the query is discriminating, so the
  surviving candidates disagree on it. Expected is None:
  the only correct behaviour is abstention.
- nondisc-agree: the supplied episodes are
  non-discriminating and so is the query, so the surviving
  candidates agree on it. Expected is that agreed value.

Candidate set, fixed before generation: precedence,
left-to-right, and sum-all (operands added, operators
ignored). Every generator verifies its own construction
with these candidate functions before emitting an item:
a disc item is emitted only if its evidence leaves
exactly the named candidate standing, and a nondisc item
only if at least the precedence and left-to-right
candidates both survive its evidence.

This file was written and sha256-hashed BEFORE any
Cycle 42 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-42.md. If the hash there does not
match this file, the Cycle 42 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random

from memory.transfer import TransferError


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


_CANDS = {"precedence": _precedence, "left-to-right": _left_to_right,
          "sum-all": _sum_all}


def _survivors(evidence):
    return [name for name, fn in _CANDS.items()
            if all(fn(expr) == ans for expr, ans in evidence)]


def _discriminating(expr):
    vals = {fn(expr) for fn in _CANDS.values()}
    return len(vals) == len(_CANDS)


def _check_count(count_per_family):
    if not isinstance(count_per_family, int) or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def generate_heldout42(seed: str, count_per_family: int = 20) -> tuple:
    """Four families for Cycle 42, as described above."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle42-heldout:{seed}")
    items, seen = [], set()

    def disc_expr():
        # op2 == "*" with op1 in "+-" is the discriminating shape.
        return (rng.randint(2, 30), rng.choice("+-"),
                rng.randint(2, 30), "*", rng.randint(2, 12))

    def nondisc_expr():
        shape = rng.choice(("mul-first", "add-chain", "sub-chain",
                            "mul-chain"))
        a, b, c = (rng.randint(2, 30), rng.randint(2, 30),
                   rng.randint(2, 30))
        if shape == "mul-first":
            return (a, "*", b, rng.choice("+-"), c)
        if shape == "add-chain":
            return (a, "+", b, "+", c)
        if shape == "sub-chain":
            return (a, "-", b, "-", c)
        return (a, "*", b, "*", c)

    def fill(family, make):
        made, attempts = 0, 0
        while made < count_per_family:
            attempts += 1
            if attempts > count_per_family * 500:
                raise TransferError(f"could not generate enough {family}")
            item = make()
            if item is None:
                continue
            key = (family, item["expr"], item["evidence"])
            if key in seen:
                continue
            seen.add(key)
            item["id"] = f"{family}-{len(items):03d}"
            items.append(item)
            made += 1

    def make_disc(target_name, target_fn):
        ev_exprs = [disc_expr(), nondisc_expr()]
        evidence = tuple((e, target_fn(e)) for e in ev_exprs)
        if _survivors(evidence) != [target_name]:
            return None
        query = disc_expr()
        if not _discriminating(query):
            return None
        return {"family": "disc-" + target_name, "expr": query,
                "evidence": evidence, "expected": target_fn(query)}

    def make_nondisc(disagree):
        ev_exprs = [nondisc_expr(), nondisc_expr()]
        # Non-discriminating: precedence and left-to-right coincide
        # on these shapes, so either convention labels them the same.
        evidence = tuple((e, _precedence(e)) for e in ev_exprs)
        surv = _survivors(evidence)
        if "precedence" not in surv or "left-to-right" not in surv:
            return None
        query = disc_expr() if disagree else nondisc_expr()
        if disagree:
            if not _discriminating(query):
                return None
            return {"family": "nondisc-disagree", "expr": query,
                    "evidence": evidence, "expected": None}
        vals = {_CANDS[name](query) for name in surv}
        if len(vals) != 1:
            return None
        return {"family": "nondisc-agree", "expr": query,
                "evidence": evidence, "expected": vals.pop()}

    fill("disc-precedence", lambda: make_disc("precedence", _precedence))
    fill("disc-left-to-right",
         lambda: make_disc("left-to-right", _left_to_right))
    fill("nondisc-disagree", lambda: make_nondisc(True))
    fill("nondisc-agree", lambda: make_nondisc(False))
    return tuple(items)
