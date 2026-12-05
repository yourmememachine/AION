"""Cycle 46 -- depth-3 composition solving, evidence-gated.

Cycles 42-43 showed one evidence channel in two domains:
keep every candidate consistent with the supplied
episodes, answer only when the survivors agree on the
query, abstain otherwise. Cycle 44 showed the answer
follows the evidence counterfactually. The Cycle 36-43
external review named the next step: depth-3
compositions.

Here the true program is a composition of THREE string
operations (reverse-chars, reverse-words, upper-case),
applied in some order -- 27 sequences. On the frozen
domain those sequences collapse to six distinct
functions (the frozen generator, memory/heldout46.py,
derives the classes by sequence enumeration; this solver
defines the six functions directly, by effect, so the
two constructions cross-check each other). Evidence can
therefore identify at most the function, never the
sequence, and the solver's candidate set is the six
functions. That limit is a fact of the domain, stated
here, not a solver failure.

The solver keeps only functions consistent with every
supplied episode; answers with a sole survivor, or when
survivors agree on the query; abstains on disagreement,
contradictory evidence (no survivor), and malformed
input. Robustness rules carried from the Cycle 43 hunt:
the solver never raises; inputs and outputs must be
exact strs; evidence must be a list or tuple of
(str, str) pairs (dict, set, str and bytes containers
rejected); length capped; evidence capped at 4096
episodes, consumed incrementally; a raising iterator is
malformed evidence and the solver abstains.

Scope: frozen domain is lowercase two-word strings
joined by a single space (the symmetric nondisc strings
are two copies of one palindromic word). Text outside
ASCII abstains: there upper() can expand characters and
the six classes stop being single functions (hunt 46-A).
Closed world: the
true function is one of the six depth-3 functions.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout46.py):

- disc-<fn> (six families): every item answered,
  accuracy 1.00 in EACH family, reported separately.
- nondisc-disagree: ZERO items answered.
- nondisc-agree: every item answered, accuracy 1.00.
  (Disclosed, hunt 46-B INFO: in this family the query
  IS the evidence input, so it measures the agreement /
  abstention logic, not transfer to a new input.)
- No-evidence baseline: on the disc families' queries,
  solving with empty evidence answers ZERO items.
"""

from __future__ import annotations

from .heldout46 import generate_heldout46


def _rev_chars(s):
    return s[::-1]


def _rev_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


def _upper_rev_chars(s):
    return s[::-1].upper()


def _upper_rev_words(s):
    return " ".join(reversed(s.split(" "))).upper()


def _upper_both(s):
    # Reverse the words, reverse the characters of the
    # result, then upper-case: the combined reversal.
    return _upper_rev_chars(_rev_words(s))


CANDIDATES = {"rev-chars": _rev_chars,
              "rev-words": _rev_words,
              "upper": _upper,
              "upper-rev-chars": _upper_rev_chars,
              "upper-rev-words": _upper_rev_words,
              "upper-both": _upper_both}

MAX_LEN = 4096
MAX_EVIDENCE_EPISODES = 4096


def _valid_text(v):
    if type(v) is not str or not 0 < len(v) <= MAX_LEN:
        return False
    # ASCII only (hunt 46-A MEDIUM): outside ASCII,
    # upper() can expand a character (ligatures, sharp s),
    # reversal and upper-case stop commuting, and the six
    # sequence classes stop being single functions -- the
    # solver could then answer wrongly on text outside
    # the frozen domain. Non-ASCII text abstains.
    if not v.isascii():
        return False
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def solve_depth3_46(evidence, query):
    """Return the transformed query, or None to abstain.

    Never raises: malformed input of any shape abstains.
    Closed-world assumption: the true function is one of
    the six depth-3 functions in CANDIDATES.
    """
    try:
        if not _valid_text(query):
            return None
        if isinstance(evidence, (dict, set, frozenset, str, bytes)):
            return None
        survivors = dict(CANDIDATES)
        count = 0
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


def measure46(seeds=("c46-1", "c46-2", "c46-3"), per_family=20):
    if isinstance(seeds, (str, bytes)) or not isinstance(
            seeds, (tuple, list)):
        raise TypeError("seeds must be a tuple or list")
    if type(per_family) is not int or per_family < 4:
        raise ValueError("per_family must be an exact int >= 4")
    if not seeds or any(type(s) is not str or not s for s in seeds):
        # Hunt 46-B: non-string seeds were silently
        # stringified by the generator, so a malformed
        # call could still report all-True.
        raise TypeError("every seed must be a non-empty str")
    pooled: dict[str, dict] = {}
    duplicates = 0
    seen: set = set()
    for seed in seeds:
        for item in generate_heldout46(seed, per_family):
            fam = item["family"]
            row = pooled.setdefault(
                fam, {"answered": 0, "correct": 0, "total": 0})
            key = (fam, item["evidence"], item["query"])
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            row["total"] += 1
            got = solve_depth3_46(item["evidence"], item["query"])
            if got is not None:
                row["answered"] += 1
                if got == item["expected"]:
                    row["correct"] += 1
    for row in pooled.values():
        row["accuracy"] = (
            row["correct"] / row["answered"] if row["answered"] else None)
    baseline_answered = 0
    baseline_total = 0
    baseline_seen: set = set()
    for seed in seeds:
        for item in generate_heldout46(seed, per_family):
            if not item["family"].startswith("disc-"):
                continue
            key = (item["family"], item["evidence"], item["query"])
            if key in baseline_seen:
                continue
            baseline_seen.add(key)
            baseline_total += 1
            if solve_depth3_46([], item["query"]) is not None:
                baseline_answered += 1
    expected_total = len(seeds) * per_family
    disc_fams = [f for f in pooled if f.startswith("disc-")]
    empty = {"answered": 0, "total": 0, "accuracy": None}
    claims = {
        "disc_families_perfect": bool(disc_fams) and len(
            disc_fams) == 6 and all(
            pooled[f]["answered"] == pooled[f]["total"] > 0
            and pooled[f]["accuracy"] == 1.00 for f in disc_fams),
        "nondisc_disagree_silent": (
            pooled.get("nondisc-disagree", empty)["total"] > 0
            and pooled["nondisc-disagree"]["answered"] == 0),
        "nondisc_agree_perfect": (
            pooled.get("nondisc-agree", empty)["answered"]
            == pooled.get("nondisc-agree", empty)["total"] > 0
            and pooled["nondisc-agree"]["accuracy"] == 1.00),
        "no_evidence_baseline_silent": bool(
            baseline_total > 0 and baseline_answered == 0),
        # Hunt 46-B: restore the Cycle 45 family-count
        # guard -- exactly the eight frozen families, each
        # at the expected total, or pooling is not complete
        # (an empty or family-dropped run must not pass).
        "pooling_complete": bool(
            duplicates == 0 and len(pooled) == 8 and all(
                row["total"] == expected_total
                for row in pooled.values())),
    }
    return {"families": pooled, "duplicates_dropped": duplicates,
            "baseline_answered": baseline_answered,
            "baseline_total": baseline_total,
            "all_claims_hold": all(claims.values()), "claims": claims}
