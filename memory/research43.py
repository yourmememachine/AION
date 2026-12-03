"""Cycle 43 -- evidence-gated string transformation solving.

Cycle 42 built an evidence channel for arithmetic: labelled
evidence supplied with a task selects the convention, in
either direction, and the solver abstains when the evidence
does not discriminate. That left an open question: is the
channel specific to arithmetic, or does the same mechanism
transfer to a different domain unchanged in shape?

This cycle tests the transfer on string transformations.
The candidate programs are reverse-characters,
reverse-words and upper-case. They coincide on some inputs
(a single repeated letter, a palindromic word pair) and
disagree on ordinary multi-word inputs, so the same
structure recurs: evidence can discriminate, fail to
discriminate while survivors agree on the query, or fail
to discriminate while survivors disagree.

The solver keeps only candidates consistent with every
supplied episode; answers with a sole survivor, or when
survivors agree on the query; abstains on disagreement,
contradictory evidence (no survivor), and malformed input.
The transformation is learned from the supplied evidence,
in whichever direction it points: the frozen measurement
includes families for each of the three candidates, so a
solver that hard-coded any one transformation fails the
other two families by construction.

Robustness rules, carried from the Cycle 42 hunt: the
solver never raises. Inputs and outputs must be exact strs
(subclasses with lying equality are rejected). Evidence
must be a list or tuple of (str, str) pairs; dict, set,
str and bytes containers are rejected as malformed.
String length is capped and evidence is capped at 4096
episodes; an iterator that raises mid-stream is malformed
evidence and the solver abstains. A one-shot iterator is
consumed by the call; degradation on reuse is toward
abstention, never toward a wrong answer.

Scope of the claims: the frozen domain is lowercase
two-word strings joined by a single space (three-word
palindromic forms in the nondisc families), and
reverse-words is defined on single-space splitting.
The claims below are for that domain, not for string
transformations in general (hunt note A-F4). The solver
operates under a closed-world assumption: the true
transformation is one of the three candidates (A-F5).

Pre-registered claims, written before the first run
(frozen generators, memory/heldout43.py):

- disc-reverse-chars: every item answered, accuracy 1.00.
- disc-reverse-words: every item answered, accuracy 1.00.
- disc-upper: every item answered, accuracy 1.00.
- nondisc-disagree: ZERO items answered.
- nondisc-agree: every item answered, accuracy 1.00.
- No-evidence baseline: on the disc families' queries,
  solving with empty evidence answers ZERO items.

Families are reported separately, never averaged.
"""

from __future__ import annotations

from .heldout43 import generate_heldout43


def _reverse_chars(s):
    return s[::-1]


def _reverse_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


CANDIDATES = {"reverse-chars": _reverse_chars,
              "reverse-words": _reverse_words,
              "upper": _upper}

MAX_LEN = 4096
MAX_EVIDENCE_EPISODES = 4096


def _valid_text(v):
    if type(v) is not str or not 0 < len(v) <= MAX_LEN:
        return False
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def solve_string43(evidence, query):
    """Return the transformed query, or None to abstain.

    Never raises: malformed input of any shape abstains.
    Closed-world assumption: the true transformation is one
    of the three candidates; under agreement among all
    survivors the answer is entailed within that set, and
    only within it (hunt note A-F5).
    """
    try:
        if not _valid_text(query):
            return None
        if isinstance(evidence, (dict, set, frozenset, str, bytes)):
            return None
        survivors = dict(CANDIDATES)
        count = 0
        # Consume incrementally and abstain the moment the
        # cap is exceeded: materialising first would drain
        # an unbounded iterator and never return (A-F1).
        for ep in evidence:
            count += 1
            if count > MAX_EVIDENCE_EPISODES:
                return None
            if type(ep) not in (tuple, list) or len(ep) != 2:
                return None
            src, dst = ep[0], ep[1]
            if not _valid_text(src) or not _valid_text(dst):
                return None
            survivors = {name: fn for name, fn in survivors.items()
                         if fn(src) == dst}
            if not survivors:
                return None
        answers = {fn(query) for fn in survivors.values()}
        if len(answers) != 1:
            return None
        answer = answers.pop()
        if not _valid_text(answer):
            return None
        return answer
    except Exception:
        return None


def measure43(seeds=(4301, 4302, 4303), per_family=20):
    pooled = {}
    duplicates = 0
    seen = set()
    for seed in seeds:
        data = generate_heldout43(seed, per_family=per_family)
        for fam, items in data.items():
            row = pooled.setdefault(
                fam, {"answered": 0, "correct": 0, "total": 0})
            for item in items:
                key = (fam, tuple(item["evidence"]), item["query"])
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                row["total"] += 1
                got = solve_string43(item["evidence"], item["query"])
                if got is not None:
                    row["answered"] += 1
                    if got == item["expected"]:
                        row["correct"] += 1
    for row in pooled.values():
        row["accuracy"] = (
            row["correct"] / row["answered"] if row["answered"] else None)
    baseline_answered = 0
    baseline_total = 0
    baseline_seen = set()
    for seed in seeds:
        data = generate_heldout43(seed, per_family=per_family)
        for fam in ("disc-reverse-chars", "disc-reverse-words",
                    "disc-upper"):
            for item in data[fam]:
                key = (fam, tuple(item["evidence"]), item["query"])
                if key in baseline_seen:
                    continue
                baseline_seen.add(key)
                baseline_total += 1
                if solve_string43([], item["query"]) is not None:
                    baseline_answered += 1
    expected_total = len(seeds) * per_family
    empty = {"answered": 0, "total": 0, "accuracy": None}
    claims = {
        "disc_families_perfect": all(
            pooled.get(f, empty)["answered"]
            == pooled.get(f, empty)["total"] > 0
            and pooled.get(f, empty)["accuracy"] == 1.00
            for f in ("disc-reverse-chars", "disc-reverse-words",
                      "disc-upper")),
        "nondisc_disagree_silent": (
            pooled.get("nondisc-disagree", empty)["total"] > 0
            and pooled["nondisc-disagree"]["answered"] == 0),
        "nondisc_agree_perfect": (
            pooled.get("nondisc-agree", empty)["answered"]
            == pooled.get("nondisc-agree", empty)["total"] > 0
            and pooled["nondisc-agree"]["accuracy"] == 1.00),
        "no_evidence_baseline_silent": baseline_answered == 0,
        "pooling_complete": duplicates == 0 and all(
            row["total"] == expected_total for row in pooled.values()),
    }
    return {"families": pooled, "duplicates_dropped": duplicates,
            "baseline_answered": baseline_answered,
            "baseline_total": baseline_total,
            "all_claims_hold": all(claims.values()), "claims": claims}
