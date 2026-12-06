"""Frozen generators for Cycle 50 -- depth-5 compositions.

Cycle 49's review named this cycle: depth-5 compositions
over the three-operation set {reverse-chars (R),
reverse-words (W), upper-case (U)} -- 3**5 = 243
sequences -- testing a falsifiable prediction registered
in internal/REVIEW-CYCLE-49.md before this file existed:
the membership ROTATES BACK to the depth-3 set (Cycle 46)
while the count stays at six.

Result of the enumeration (derived in this file and
cross-checked against an independent oracle in the
tests): the 243 sequences collapse to exactly SIX
distinct functions on the frozen domain (lowercase
two-word strings, single space):

  reverse-chars, reverse-words, and each of upper,
  upper+reverse-chars, upper+reverse-words and
  upper+reverse-each-word.

The prediction HOLDS, with its scope in the same
sentence: over this operation set and domain, the
non-upper classes at odd depth 5 are rev-chars and
rev-words -- the depth-3 membership -- whereas at even
depth 4 (Cycle 50) they were identity and rev-each.
Together with Cycles 46/48 this is the parity pattern:
the reversal part of a sequence is a product in the
four-element reversal group {identity, rev-chars,
rev-words, rev-each}; a product of k reversal steps
without upper lands in the coset determined by the
parity of k on this domain, and the full partition is
the enumeration, not the hand argument -- the tests
recompute it from scratch.

Evidence can identify the FUNCTION but never the
sequence: distinct sequences in one class are the same
function on every input in the frozen domain (scope:
lowercase two-word strings, single space). Claims are
about functions.

Families:

- disc-<fn> (six families): the true function is one of
  the six; evidence is two generic episodes (asymmetric
  word lengths, all-distinct letters) whose outputs
  differ under all six functions, so the evidence
  discriminates the function fully (scope: generic
  episodes as constructed here).
- nondisc-disagree: evidence is a single symmetric
  episode (two copies of one palindromic word, mapped
  to their upper form when the true function carries
  upper, or left unchanged when it does not). The
  same-case functions survive (two non-upper, four
  upper) and they disagree on a generic query, so a
  correct solver abstains (scope: generic queries).
- nondisc-agree: the same weak evidence, but the query
  is the symmetric string itself, on which every
  surviving function agrees, so every item is answered
  correctly. (Disclosed: in this family the query IS
  the evidence input, so it measures the agreement /
  abstention logic, not transfer to a new input.)

Improvements applied at build time, from the earlier
hunts: the generator validates its seed (exact non-empty
str) instead of silently stringifying aliased seeds,
and its construction check validates FUNCTION_CLASSES
against the enumerated partition instead of only
counting functions.

This file was written and sha256-hashed BEFORE any
Cycle 50 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-50.md and pinned in the tests.
If the hash there does not match this file, the
Cycle 50 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure
(scope: exact-str seeds, validated below).
"""

from __future__ import annotations

import itertools
import random

from memory.transfer import TransferError


def _check_count(count_per_family):
    if type(count_per_family) is not int or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def _check_seed(seed):
    if type(seed) is not str or not seed:
        raise TransferError("seed must be a non-empty str")


def _rev_chars(s):
    return s[::-1]


def _rev_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


_OPS = {"R": _rev_chars, "W": _rev_words, "U": _upper}

# The six function classes, named by effect. Each entry
# lists every depth-4 sequence realising it, derived by
# enumeration over probe inputs (see _all_functions) and
# cross-checked in the tests against an independent
# oracle partition.
FUNCTION_CLASSES = {
    "rev-chars": (
              "RRRRR", "RRRWW", "RRWRW", "RRWWR",
              "RWRRW", "RWRWR", "RWWRR", "RWWWW",
              "WRRRW", "WRRWR", "WRWRR", "WRWWW",
              "WWRRR", "WWRWW", "WWWRW", "WWWWR"),
    "rev-words": (
              "RRRRW", "RRRWR", "RRWRR", "RRWWW",
              "RWRRR", "RWRWW", "RWWRW", "RWWWR",
              "WRRRR", "WRRWW", "WRWRW", "WRWWR",
              "WWRRW", "WWRWR", "WWWRR", "WWWWW"),
    "upper": (
              "RRRRU", "RRRUR", "RRWWU", "RRWUW",
              "RRURR", "RRUWW", "RRUUU", "RWRWU",
              "RWRUW", "RWWRU", "RWWUR", "RWURW",
              "RWUWR", "RURRR", "RURWW", "RURUU",
              "RUWRW", "RUWWR", "RUURU", "RUUUR",
              "WRRWU", "WRRUW", "WRWRU", "WRWUR",
              "WRURW", "WRUWR", "WWRRU", "WWRUR",
              "WWWWU", "WWWUW", "WWURR", "WWUWW",
              "WWUUU", "WURRW", "WURWR", "WUWRR",
              "WUWWW", "WUWUU", "WUUWU", "WUUUW",
              "URRRR", "URRWW", "URRUU", "URWRW",
              "URWWR", "URURU", "URUUR", "UWRRW",
              "UWRWR", "UWWRR", "UWWWW", "UWWUU",
              "UWUWU", "UWUUW", "UURRU", "UURUR",
              "UUWWU", "UUWUW", "UUURR", "UUUWW",
              "UUUUU"),
    "upper-rev-chars": (
              "RRRUU", "RRURU", "RRUUR", "RWWUU",
              "RWUWU", "RWUUW", "RURRU", "RURUR",
              "RUWWU", "RUWUW", "RUURR", "RUUWW",
              "RUUUU", "WRWUU", "WRUWU", "WRUUW",
              "WWRUU", "WWURU", "WWUUR", "WURWU",
              "WURUW", "WUWRU", "WUWUR", "WUURW",
              "WUUWR", "URRRU", "URRUR", "URWWU",
              "URWUW", "URURR", "URUWW", "URUUU",
              "UWRWU", "UWRUW", "UWWRU", "UWWUR",
              "UWURW", "UWUWR", "UURRR", "UURWW",
              "UURUU", "UUWRW", "UUWWR", "UUURU",
              "UUUUR"),
    "upper-rev-words": (
              "RRWUU", "RRUWU", "RRUUW", "RWRUU",
              "RWURU", "RWUUR", "RURWU", "RURUW",
              "RUWRU", "RUWUR", "RUURW", "RUUWR",
              "WRRUU", "WRURU", "WRUUR", "WWWUU",
              "WWUWU", "WWUUW", "WURRU", "WURUR",
              "WUWWU", "WUWUW", "WUURR", "WUUWW",
              "WUUUU", "URRWU", "URRUW", "URWRU",
              "URWUR", "URURW", "URUWR", "UWRRU",
              "UWRUR", "UWWWU", "UWWUW", "UWURR",
              "UWUWW", "UWUUU", "UURRW", "UURWR",
              "UUWRR", "UUWWW", "UUWUU", "UUUWU",
              "UUUUW"),
    "upper-rev-each": (
              "RRRWU", "RRRUW", "RRWRU", "RRWUR",
              "RRURW", "RRUWR", "RWRRU", "RWRUR",
              "RWWWU", "RWWUW", "RWURR", "RWUWW",
              "RWUUU", "RURRW", "RURWR", "RUWRR",
              "RUWWW", "RUWUU", "RUUWU", "RUUUW",
              "WRRRU", "WRRUR", "WRWWU", "WRWUW",
              "WRURR", "WRUWW", "WRUUU", "WWRWU",
              "WWRUW", "WWWRU", "WWWUR", "WWURW",
              "WWUWR", "WURRR", "WURWW", "WURUU",
              "WUWRW", "WUWWR", "WUURU", "WUUUR",
              "URRRW", "URRWR", "URWRR", "URWWW",
              "URWUU", "URUWU", "URUUW", "UWRRR",
              "UWRWW", "UWRUU", "UWWRW", "UWWWR",
              "UWURU", "UWUUR", "UURWU", "UURUW",
              "UUWRU", "UUWUR", "UUURW", "UUUWR"),
}


def _apply_seq(seq, s):
    for op in seq:
        s = _OPS[op](s)
    return s


def _all_functions():
    """Map each distinct depth-4 function (by its outputs
    on probe inputs) to one representative sequence."""
    probes = ("ab cde", "fgh ij", "kl mno")
    seen = {}
    for seq in itertools.product("RWU", repeat=5):
        key = tuple(_apply_seq(seq, p) for p in probes)
        seen.setdefault(key, "".join(seq))
    return seen


def _partition():
    """Full partition of the 243 sequences by effect on
    probe inputs, as sets of sequence strings."""
    probes = ("ab cde", "fgh ij", "kl mno")
    part = {}
    for seq in itertools.product("RWU", repeat=5):
        key = tuple(_apply_seq(seq, p) for p in probes)
        part.setdefault(key, set()).add("".join(seq))
    return {frozenset(v) for v in part.values()}


def _fill(items, seen, family, count, make):
    made, attempts = 0, 0
    while made < count:
        attempts += 1
        if attempts > count * 500:
            raise TransferError(f"could not generate enough {family} items")
        item = make()
        key = (family, tuple(item["evidence"]), item["query"])
        if key in seen:
            continue
        seen.add(key)
        items.append({"id": f"{family}-{len(items):03d}",
                      "family": family, **item})
        made += 1


_LETTERS = "abcdefghjkmnpqrstuvwxyz"


def generate_heldout50(seed: str, count_per_family: int = 20) -> tuple:
    """Eight families for Cycle 50: six discriminating,
    one nondiscriminating-disagree, one nondisc-agree."""
    _check_count(count_per_family)
    _check_seed(seed)
    rng = random.Random(f"cycle50-heldout:{seed}")
    items, seen = [], set()

    # Construction check (not a measurement): the frozen
    # collapse claim in the header must hold on probes,
    # AND the hard-coded FUNCTION_CLASSES must equal the
    # enumerated partition (Cycle 47 hunt F4, closed at
    # build time here).
    if len(_all_functions()) != 6:
        raise TransferError("depth-5 collapse to six functions failed")
    if _partition() != {frozenset(v) for v in FUNCTION_CLASSES.values()}:
        raise TransferError("FUNCTION_CLASSES does not match enumeration")

    def generic_word(min_len, max_len, used):
        while True:
            w = "".join(rng.choice(_LETTERS)
                        for _ in range(rng.randint(min_len, max_len)))
            if len(set(w)) == len(w) and not (set(w) & used):
                return w

    def generic_string():
        used: set = set()
        w1 = generic_word(2, 3, used)
        used |= set(w1)
        w2 = generic_word(3, 4, used)
        if len(w1) == len(w2):
            w2 = w2 + rng.choice([c for c in _LETTERS
                                  if c not in used and c not in w2])
        return f"{w1} {w2}"

    def make_disc(fn_name):
        seq = rng.choice(FUNCTION_CLASSES[fn_name])
        ev = []
        for _ in range(2):
            src = generic_string()
            ev.append((src, _apply_seq(seq, src)))
        query = generic_string()
        return {"evidence": tuple(ev), "query": query,
                "expected": _apply_seq(seq, query)}

    def make_nondisc(agree):
        # True function either carries upper or not; the
        # single symmetric episode cannot tell which of
        # the same-case functions it is (two non-upper
        # survivors, four upper survivors).
        carries_upper = rng.random() < 0.5
        pool = [fn for fn in FUNCTION_CLASSES
                if fn.startswith("upper")]
        if not carries_upper:
            pool = ["rev-chars", "rev-words"]
        seq = rng.choice(FUNCTION_CLASSES[rng.choice(pool)])
        # Symmetric source: two copies of one palindromic
        # word. Every reversal fixes it and upper maps it
        # to its upper form, so the episode separates only
        # upper-carrying functions from the rest.
        half = "".join(rng.choice(_LETTERS)
                       for _ in range(rng.randint(2, 3)))
        word = half + half[::-1] if rng.random() < 0.5 \
            else half + half[-2::-1]
        src = f"{word} {word}"
        ev = ((src, _apply_seq(seq, src)),)
        query = src if agree else generic_string()
        return {"evidence": ev, "query": query,
                "expected": _apply_seq(seq, query)}

    makers = []
    for fn_name in FUNCTION_CLASSES:
        makers.append((f"disc-{fn_name}",
                       (lambda fn=fn_name: make_disc(fn))))
    makers.append(("nondisc-disagree", lambda: make_nondisc(False)))
    makers.append(("nondisc-agree", lambda: make_nondisc(True)))
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
