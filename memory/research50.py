"""Cycle 50 -- depth-5 solving over three operations.

Cycle 46 ran depth-3 compositions over {reverse-chars,
reverse-words, upper-case} (27 sequences, six distinct
functions); Cycle 48 ran depth 4 (81 sequences, six
functions, membership rotated to identity/rev-each in
the non-upper classes). Cycle 50 tests the prediction
registered in internal/REVIEW-CYCLE-49.md: at depth 5
(243 sequences) the membership rotates BACK to the
depth-3 set while the count stays at six.

Answer, with its scope in the same sentence: on the
frozen domain (lowercase two-word strings joined by a
single space), the 243 depth-5 sequences collapse to
exactly six distinct functions -- the same COUNT as
depths 3 and 4 -- and the non-upper classes are again
rev-chars and rev-words, the depth-3 membership. The
parity account from Cycle 48 therefore survives a
pre-registered falsifiable test: odd depth returns the
odd-depth membership, even depth the even-depth one
(scope: this operation set and domain; the enumeration
in the frozen generator is the evidence). Note the
depth-3 candidate NAMING differs in one label: Cycle 46
called the last class "upper-both"; it is the same
function as "upper-rev-each" here, and a test pins that
equivalence instead of assuming it. The solver's
candidate set is the six depth-5 functions, defined
directly by effect; the frozen generator
(memory/heldout50.py) derives the same six by
enumerating all 243 sequences, so the two constructions
cross-check each other.

Evidence can identify the function, never the
sequence -- a domain fact (scope: the frozen domain
above), stated here, not a solver failure.

The solver keeps only functions consistent with every
supplied episode; answers with a sole survivor, or when
survivors agree on the query; abstains on disagreement,
contradictory evidence (no survivor), and malformed
input. Robustness rules carried from the earlier hunts:
the solver never raises on an Exception (scope:
BaseException subclasses such as KeyboardInterrupt are
deliberately not caught); inputs and outputs must be
exact strs; evidence is consumed as an iterable of
(str, str) pairs -- each episode a tuple or list --
while dict, set, str and bytes containers are rejected
as the evidence container itself; length capped; evidence capped at 4096
episodes, consumed incrementally; a raising iterator
raising an Exception is malformed evidence and the
solver abstains.

Scope: the MEASUREMENT domain is lowercase two-word
strings joined by a single space (the symmetric nondisc
strings are two copies of one palindromic word). The
solver itself validates only ASCII + length and answers
on wider ASCII text; no measurement claim is made
outside the frozen domain (scope of every measurement
claim below: the frozen domain). Text outside ASCII
abstains: there upper() can expand characters and the
classes stop being single functions. Closed world: the
true function is one of the six depth-5 functions.

Pooling is duplicate-aware from the start (Cycle 47
rule): the nondisc-agree key space is tiny (query ==
evidence source, two keys per source, scope: that
family), so distinct seeds can regenerate the same
item; per-family totals plus per-family duplicates
must equal the expected total, duplicates_dropped is
reported openly, and duplicate seeds are rejected up
front as a caller error. The dedup key includes
expected (Cycle 48 hunt fix), and the measurement
checks family correspondence against the named
candidate functions (Cycle 49 hunt fix): claims never
group by the generator's own labels unchecked.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout50.py, sha256
b5fd51d3b1bd6f34f9e2bf5155b08a4a775eac5545519ef3a4b2e4f6d745ac4a):

- disc-<fn> (six families): every item answered,
  accuracy 1.00 in EACH family, reported separately.
- nondisc-disagree: ZERO items answered.
- nondisc-agree: every item answered, accuracy 1.00.
  (Disclosed: in this family the query IS the evidence
  input, so it measures the agreement / abstention
  logic, not transfer to a new input.)
- No-evidence baseline: on the disc families' queries
  (scope: generic queries, as constructed in the frozen
  generator), solving with empty evidence answers ZERO
  items. (On a fixed-point query -- text every candidate
  maps to itself, such as "!!!" -- the survivors-agree
  rule answers with no evidence; that answer is forced
  under the closed world, and a test pins it.)
"""

from __future__ import annotations

from .heldout50 import generate_heldout50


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


def _upper_rev_each(s):
    return " ".join(w[::-1] for w in s.split(" ")).upper()

CANDIDATES = {"rev-chars": _rev_chars,
              "rev-words": _rev_words,
              "upper": _upper,
              "upper-rev-chars": _upper_rev_chars,
              "upper-rev-words": _upper_rev_words,
              "upper-rev-each": _upper_rev_each}


MAX_LEN = 4096
MAX_EVIDENCE_EPISODES = 4096


def _valid_text(v):
    if type(v) is not str or not 0 < len(v) <= MAX_LEN:
        return False
    # ASCII only: outside ASCII, upper() can expand a
    # character, reversal and upper-case stop commuting,
    # and the classes stop being single functions.
    # Non-ASCII text abstains.
    if not v.isascii():
        return False
    return True


def solve_depth5_50(evidence, query):
    """Return the transformed query, or None to abstain.

    Never raises on an Exception: malformed input of any
    shape abstains. (BaseException subclasses are
    deliberately not caught.)
    Closed-world assumption: the true function is one of
    the six depth-5 functions in CANDIDATES.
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


def measure50(seeds=("c50-1", "c50-2", "c50-3"), per_family=20):
    if isinstance(seeds, (str, bytes)) or not isinstance(
            seeds, (tuple, list)):
        raise TypeError("seeds must be a tuple or list")
    if type(per_family) is not int or per_family < 4:
        raise ValueError("per_family must be an exact int >= 4")
    if not seeds or any(type(s) is not str or not s for s in seeds):
        raise TypeError("every seed must be a non-empty str")
    if len(set(seeds)) != len(seeds):
        raise TypeError("seeds must be distinct")
    pooled: dict[str, dict] = {}
    duplicates = 0
    duplicates_by_family: dict[str, int] = {}
    seen: set = set()
    # Cycle 49 hunt fix, applied from the start: family
    # labels must correspond to the named candidate
    # function -- for a disc-<fn> item, the expected
    # value and every evidence output must equal
    # CANDIDATES[fn] applied to the query / source.
    correspondence_ok = True
    correspondence_checked = 0
    nondisc_ok = True
    nondisc_checked = 0
    for seed in seeds:
        for item in generate_heldout50(seed, per_family):
            fam = item["family"]
            if fam.startswith("disc-"):
                fn = CANDIDATES.get(fam[len("disc-"):])
                correspondence_checked += 1
                if fn is None or item["expected"] != fn(item["query"]) \
                        or any(fn(s) != d
                               for s, d in item["evidence"]):
                    correspondence_ok = False
            elif fam.startswith("nondisc-"):
                # Hunt 50-A/B F1, fixed in reconciliation:
                # a nondisc item's expected must be realised
                # by at least one evidence-consistent
                # candidate, or the measurement cannot
                # detect a wrong expected in that family
                # (the disagree claim alone only counts
                # answers, never checks expected).
                nondisc_checked += 1
                survivors = [
                    fn for fn in CANDIDATES.values()
                    if all(fn(s) == d
                           for s, d in item["evidence"])]
                if not survivors or not any(
                        fn(item["query"]) == item["expected"]
                        for fn in survivors):
                    nondisc_ok = False
            row = pooled.setdefault(
                fam, {"answered": 0, "correct": 0, "total": 0})
            # Hunt 48-B: the dedup key includes expected.
            # In nondisc-disagree the weak evidence leaves
            # several survivors, so the same
            # (family, evidence, query) key could in
            # principle carry a different expected value;
            # keying on expected as well makes such an
            # item count separately (and break
            # pooling_complete, surfacing the anomaly)
            # instead of being silently dropped.
            key = (fam, item["evidence"], item["query"],
                   item["expected"])
            if key in seen:
                duplicates += 1
                duplicates_by_family[fam] = (
                    duplicates_by_family.get(fam, 0) + 1)
                continue
            seen.add(key)
            row["total"] += 1
            got = solve_depth5_50(item["evidence"], item["query"])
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
        for item in generate_heldout50(seed, per_family):
            if not item["family"].startswith("disc-"):
                continue
            key = (item["family"], item["evidence"], item["query"],
                   item["expected"])
            if key in baseline_seen:
                continue
            baseline_seen.add(key)
            baseline_total += 1
            if solve_depth5_50([], item["query"]) is not None:
                baseline_answered += 1
    expected_total = len(seeds) * per_family
    disc_fams = [f for f in pooled if f.startswith("disc-")]
    # Cycle 49 hunt fix: claims check exact family NAMES,
    # and the baseline total must equal the deduplicated
    # disc total.
    expected_disc = {f"disc-{name}" for name in CANDIDATES}
    expected_families = expected_disc | {
        "nondisc-disagree", "nondisc-agree"}
    disc_total = sum(pooled[f]["total"] for f in disc_fams)
    empty = {"answered": 0, "total": 0, "accuracy": None}
    claims = {
        "family_correspondence": bool(
            correspondence_checked > 0 and correspondence_ok),
        "nondisc_correspondence": bool(
            nondisc_checked > 0 and nondisc_ok),
        "disc_families_perfect": bool(disc_fams) and len(
            disc_fams) == 6 and set(disc_fams) == expected_disc
            and all(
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
            baseline_total > 0 and baseline_answered == 0
            and baseline_total == disc_total),
        # Exactly the eight frozen families, each complete
        # once cross-seed duplicates are accounted for
        # (duplicate-aware, Cycle 47 rule), or pooling is
        # not complete.
        "pooling_complete": bool(
            len(pooled) == 8 and set(pooled) == expected_families
            and all(
                row["total"] + duplicates_by_family.get(fam, 0)
                == expected_total
                for fam, row in pooled.items())),
    }
    return {"families": pooled, "duplicates_dropped": duplicates,
            "duplicates_by_family": duplicates_by_family,
            "baseline_answered": baseline_answered,
            "baseline_total": baseline_total,
            "all_claims_hold": all(claims.values()), "claims": claims}
