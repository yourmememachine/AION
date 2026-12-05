"""Cycle 47 -- depth-3 solving over a wider operation set.

Cycle 46 ran depth-3 compositions over three operations
(27 sequences, six distinct functions). Cycle 47 widens
the set to four operations -- reverse-chars, reverse-
words, upper-case, reverse-each-word -- giving 64
depth-3 sequences that collapse to eight distinct
functions on the frozen domain (the frozen generator,
memory/heldout47.py, derives the classes by sequence
enumeration; this solver defines the eight functions
directly, by effect, so the two constructions
cross-check each other).

New at this width: the identity is one of the eight --
a depth-3 program can do nothing at all, and the solver
must be able to return the query unchanged when the
evidence says so. With no evidence, on a GENERIC query
the eight survivors disagree, so the solver abstains --
that is the scoped baseline claim below. (Hunt 47-A
correction: on a query every candidate maps to the same
string -- reversal- and upper-invariant text such as
"!!!" or "A A" -- the survivors-agree rule answers with
no evidence at all. That answer is forced under the
closed world, whichever function is true; the baseline
claim was never about such fixed-point queries, and a
test now pins the behaviour.)

The solver keeps only functions consistent with every
supplied episode; answers with a sole survivor, or when
survivors agree on the query; abstains on disagreement,
contradictory evidence (no survivor), and malformed
input. Robustness rules carried from the earlier hunts:
the solver never raises; inputs and outputs must be
exact strs; evidence must be a list or tuple of
(str, str) pairs (dict, set, str and bytes containers
rejected); length capped; evidence capped at 4096
episodes, consumed incrementally; a raising iterator is
malformed evidence and the solver abstains.

Scope: the MEASUREMENT domain is lowercase two-word
strings joined by a single space (the symmetric nondisc
strings are two copies of one palindromic word). The
solver itself validates only ASCII + length and answers
on wider ASCII text; hunt 47-A verified by partition
probe and fuzz that the eight classes still coincide
with the 64 sequences on wider ASCII shapes, and a test
now pins that partition -- but no measurement claim is
made outside the frozen domain. Text outside ASCII
abstains: there upper() can expand characters and
the eight classes stop being single functions (Cycle 46
hunt). Closed world: the true function is one of the
eight depth-3 functions over the wider set.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout47.py, sha256
93c62b8149b65356d39055eb7204518093f954c3c8b3bb374503577a7a828085):

- disc-<fn> (eight families): every item answered,
  accuracy 1.00 in EACH family, reported separately.
- nondisc-disagree: ZERO items answered.
- nondisc-agree: every item answered, accuracy 1.00.
  (Disclosed, as in Cycle 46: in this family the query
  IS the evidence input, so it measures the agreement /
  abstention logic, not transfer to a new input.)
- No-evidence baseline: on the disc families' queries,
  solving with empty evidence answers ZERO items.
"""

from __future__ import annotations

from .heldout47 import generate_heldout47


def _identity(s):
    return s


def _rev_chars(s):
    return s[::-1]


def _rev_words(s):
    return " ".join(reversed(s.split(" ")))


def _rev_each(s):
    return " ".join(w[::-1] for w in s.split(" "))


def _upper(s):
    return s.upper()


def _upper_rev_chars(s):
    return s[::-1].upper()


def _upper_rev_words(s):
    return " ".join(reversed(s.split(" "))).upper()


def _upper_rev_each(s):
    return " ".join(w[::-1] for w in s.split(" ")).upper()


CANDIDATES = {"identity": _identity,
              "rev-chars": _rev_chars,
              "rev-words": _rev_words,
              "rev-each": _rev_each,
              "upper": _upper,
              "upper-rev-chars": _upper_rev_chars,
              "upper-rev-words": _upper_rev_words,
              "upper-rev-each": _upper_rev_each}

MAX_LEN = 4096
MAX_EVIDENCE_EPISODES = 4096


def _valid_text(v):
    if type(v) is not str or not 0 < len(v) <= MAX_LEN:
        return False
    # ASCII only (Cycle 46 hunt): outside ASCII, upper()
    # can expand a character, reversal and upper-case
    # stop commuting, and the classes stop being single
    # functions. Non-ASCII text abstains.
    if not v.isascii():
        return False
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def solve_depth3_wide_47(evidence, query):
    """Return the transformed query, or None to abstain.

    Never raises on malformed input: any input whose
    handling raises an Exception abstains. (BaseException
    subclasses such as KeyboardInterrupt are deliberately
    not caught -- hunt 47-A.)
    Closed-world assumption: the true function is one of
    the eight depth-3 functions in CANDIDATES.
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


def measure47(seeds=("c47-1", "c47-2", "c47-3"), per_family=20):
    if isinstance(seeds, (str, bytes)) or not isinstance(
            seeds, (tuple, list)):
        raise TypeError("seeds must be a tuple or list")
    if type(per_family) is not int or per_family < 4:
        raise ValueError("per_family must be an exact int >= 4")
    if not seeds or any(type(s) is not str or not s for s in seeds):
        raise TypeError("every seed must be a non-empty str")
    if len(set(seeds)) != len(seeds):
        # Hunt 47-B: duplicate seeds were reported as a
        # measurement failure; they are a caller error.
        raise TypeError("seeds must be distinct")
    pooled: dict[str, dict] = {}
    duplicates = 0
    duplicates_by_family: dict[str, int] = {}
    seen: set = set()
    for seed in seeds:
        for item in generate_heldout47(seed, per_family):
            fam = item["family"]
            row = pooled.setdefault(
                fam, {"answered": 0, "correct": 0, "total": 0})
            key = (fam, item["evidence"], item["query"])
            if key in seen:
                duplicates += 1
                duplicates_by_family[fam] = (
                    duplicates_by_family.get(fam, 0) + 1)
                continue
            seen.add(key)
            row["total"] += 1
            got = solve_depth3_wide_47(item["evidence"], item["query"])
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
        for item in generate_heldout47(seed, per_family):
            if not item["family"].startswith("disc-"):
                continue
            key = (item["family"], item["evidence"], item["query"])
            if key in baseline_seen:
                continue
            baseline_seen.add(key)
            baseline_total += 1
            if solve_depth3_wide_47([], item["query"]) is not None:
                baseline_answered += 1
    expected_total = len(seeds) * per_family
    disc_fams = [f for f in pooled if f.startswith("disc-")]
    empty = {"answered": 0, "total": 0, "accuracy": None}
    claims = {
        "disc_families_perfect": bool(disc_fams) and len(
            disc_fams) == 8 and all(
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
        # Family-count guard: exactly the ten frozen
        # families, each complete once cross-seed
        # duplicates are accounted for, or pooling is not
        # complete (an empty or family-dropped run must
        # not pass). Hunt 47-B: the nondisc-agree key
        # space is tiny (query == evidence source, two
        # keys per source), so distinct seeds can
        # regenerate the same item; that collision is a
        # generator-space property, not an incomplete
        # run, and duplicates_dropped reports it openly.
        "pooling_complete": bool(
            len(pooled) == 10 and all(
                row["total"] + duplicates_by_family.get(fam, 0)
                == expected_total
                for fam, row in pooled.items())),
    }
    return {"families": pooled, "duplicates_dropped": duplicates,
            "duplicates_by_family": duplicates_by_family,
            "baseline_answered": baseline_answered,
            "baseline_total": baseline_total,
            "all_claims_hold": all(claims.values()), "claims": claims}
