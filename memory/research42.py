"""Cycle 42 -- evidence-gated expression solving.

Cycle 35's open gap, stated plainly there: the public
expression episodes cannot distinguish the precedence
program from the left-to-right program (they coincide on
every public item), derivation abstained on the tie, and
the shifted arithmetic family -- exactly the forms the two
programs disagree on -- scored 0.00. That gap is a property
of the evidence, not of effort: the tie is unbreakable from
that data.

This cycle does not pretend otherwise, and it does not
reach for new practice data of its own choosing. It builds
the missing channel: when labelled evidence episodes are
supplied WITH a task, the solver

- keeps only the candidate programs consistent with every
  supplied episode;
- answers with the sole survivor when exactly one remains;
- answers when several survive but all agree on this
  query (the agreement-gated rule from the Cycle 35 fix
  round, applied at task time);
- abstains when the survivors disagree on the query, when
  no candidate survives (the evidence contradicts every
  known convention -- reported, never forced), and when
  the input is malformed.

The convention is therefore LEARNED FROM THE SUPPLIED
EVIDENCE, in whichever direction the evidence points: the
frozen measurement includes a family whose evidence
supports left-to-right, where a solver that hard-coded the
standard precedence convention would fail every item.

What this cycle does NOT claim: the original shifted tier,
which supplies no evidence, is unchanged -- with no
evidence the candidates disagree on discriminating queries
and the solver abstains there too (measured below as the
no-evidence baseline). The gap closes only for tasks that
carry discriminating evidence. That is the honest shape of
the fix: an underdetermined question becomes answerable
when, and only when, the missing evidence is provided.

Robustness rules (bug-hunt fixes, Cycle 42 review F1-F3,
F5): the solver never raises. Operands and answers must be
exact ints (type is int -- subclasses with lying equality
are rejected), operators exact strs, evidence a list or
tuple of episodes (a dict is not an episode collection:
its values would be silently ignored). Operand magnitude
is capped at 10**12 and evidence at 4096 episodes; an
iterator that raises mid-stream, or any comparison that
raises, is malformed evidence and the solver abstains.
Evidence should be a reusable collection: a one-shot
iterator is consumed by the call (hunt note F6 -- the
degradation on reuse is toward abstention, never toward a
wrong answer, and it is disclosed rather than hidden).

Pre-registered claims, written before the first run
(frozen generators, memory/heldout42.py):

- disc-precedence: every item answered, accuracy 1.00.
- disc-left-to-right: every item answered, accuracy 1.00.
- nondisc-disagree: ZERO items answered.
- nondisc-agree: every item answered, accuracy 1.00.
- No-evidence baseline: on the disc families' queries,
  solving with empty evidence answers ZERO items.

Families are reported separately, never averaged.
"""

from __future__ import annotations

from .heldout42 import generate_heldout42

_OPS = ("+", "-", "*")


def _apply(a, op, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def _eval_precedence(expr):
    a, op1, b, op2, c = expr
    if op2 == "*" and op1 in "+-":
        return _apply(a, op1, _apply(b, op2, c))
    return _apply(_apply(a, op1, b), op2, c)


def _eval_left_to_right(expr):
    a, op1, b, op2, c = expr
    return _apply(_apply(a, op1, b), op2, c)


def _eval_sum_all(expr):
    a, _o1, b, _o2, c = expr
    return a + b + c


CANDIDATES = {"precedence": _eval_precedence,
              "left-to-right": _eval_left_to_right,
              "sum-all": _eval_sum_all}


MAX_ABS_OPERAND = 10 ** 12
MAX_EVIDENCE_EPISODES = 4096


def _valid_expr(expr):
    if not isinstance(expr, (tuple, list)) or len(expr) != 5:
        return None
    a, op1, b, op2, c = expr
    # Exact types only: an int/str subclass can carry lying
    # equality and produce answers no candidate computes
    # (bug-hunt F5), or raise inside a comparison (F1).
    if any(type(v) is not int for v in (a, b, c)):
        return None
    if any(abs(v) > MAX_ABS_OPERAND for v in (a, b, c)):
        return None
    if type(op1) is not str or type(op2) is not str:
        return None
    if op1 not in _OPS or op2 not in _OPS:
        return None
    return (a, op1, b, op2, c)


def consistent_candidates(evidence):
    """Candidate names consistent with every evidence episode.

    Returns None when the evidence itself is malformed (a
    caller mistake the solver must not silently absorb), and
    a possibly-empty list otherwise. An empty list means the
    evidence contradicts every known candidate.
    """
    if evidence is None or isinstance(
            evidence, (dict, set, frozenset, str, bytes, bytearray)):
        # A dict is not an episode collection: iterating it
        # yields keys only and its values -- the answers --
        # would be silently ignored (bug-hunt F3).
        return None
    try:
        episodes = []
        for episode in evidence:
            episodes.append(episode)
            if len(episodes) > MAX_EVIDENCE_EPISODES:
                return None
    except Exception:
        # An iterator that raises mid-stream is malformed
        # evidence, whatever the exception (bug-hunt F1).
        return None
    survivors = list(CANDIDATES)
    for episode in episodes:
        if not isinstance(episode, (tuple, list)) or len(episode) != 2:
            return None
        expr = _valid_expr(episode[0])
        ans = episode[1]
        if expr is None or type(ans) is not int:
            return None
        try:
            survivors = [name for name in survivors
                         if CANDIDATES[name](expr) == ans]
        except Exception:
            return None
    return survivors


def solve_expression42(expr, evidence=()):
    """Answer an expression query from supplied evidence, or None.

    None means abstention: malformed input, malformed or
    contradictory evidence, or surviving candidates that
    disagree on this query.
    """
    query = _valid_expr(expr)
    if query is None:
        return None
    survivors = consistent_candidates(evidence)
    if not survivors:
        return None
    answers = {CANDIDATES[name](query) for name in survivors}
    if len(answers) != 1:
        return None
    return answers.pop()


def _run(items, use_evidence=True):
    answered = correct = scored = 0
    for item in items:
        out = solve_expression42(
            item["expr"], item["evidence"] if use_evidence else ())
        if item["expected"] is not None:
            scored += 1
        if out is None:
            continue
        answered += 1
        if item["expected"] is not None and out == item["expected"]:
            correct += 1
    n = len(items)
    # Accuracy is over scored items only: a family whose
    # expected value is None (abstention is the claim)
    # reports accuracy None, not a misleading 0.0
    # (bug-hunt, Cycle 42 review).
    return {"n": n, "answered": answered, "correct": correct,
            "accuracy": correct / scored if scored else None}


def run_research42(*, seeds=("c42-1", "c42-2", "c42-3"),
                   per_family=20) -> dict:
    pooled: dict[str, list] = {}
    seen: set = set()
    duplicates_dropped = 0
    for seed in seeds:
        for item in generate_heldout42(seed, per_family):
            key = (item["family"], item["expr"], item["evidence"])
            if key in seen:
                duplicates_dropped += 1
                continue
            seen.add(key)
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    for family in sorted(pooled):
        families[family] = _run(pooled[family])

    disc_items = pooled["disc-precedence"] + pooled["disc-left-to-right"]
    baseline = _run(disc_items, use_evidence=False)

    claims = {
        "disc-precedence-accuracy": bool(
            families["disc-precedence"]["accuracy"] == 1.0
            and families["disc-precedence"]["answered"]
            == families["disc-precedence"]["n"]),
        "disc-left-to-right-accuracy": bool(
            families["disc-left-to-right"]["accuracy"] == 1.0
            and families["disc-left-to-right"]["answered"]
            == families["disc-left-to-right"]["n"]),
        "nondisc-disagree-abstains": bool(
            families["nondisc-disagree"]["answered"] == 0),
        "nondisc-agree-accuracy": bool(
            families["nondisc-agree"]["accuracy"] == 1.0
            and families["nondisc-agree"]["answered"]
            == families["nondisc-agree"]["n"]),
        "no-evidence-abstains-on-discriminating": bool(
            baseline["answered"] == 0),
        # Pooling integrity: a repeated-seed call must not be
        # presentable as fresh data (bug-hunt, Cycle 42 review).
        "pooling-complete": bool(
            duplicates_dropped == 0
            and all(entry["n"] == per_family * len(seeds)
                    for entry in families.values())),
    }
    return {"families": families, "claims": claims,
            "no_evidence_baseline": baseline,
            "duplicates_dropped": duplicates_dropped,
            "all_claims_hold": all(claims.values())}
