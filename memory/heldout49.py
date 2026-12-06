"""Frozen generators for Cycle 49 -- depth-4 compositions
over the wider four-operation set.

Cycle 48's record named this cycle: depth-4 compositions
over the wider operation set {reverse-chars (R),
reverse-words (W), upper-case (U), reverse-each-word
(V)} -- 4**4 = 256 sequences -- checking whether the
class count stays at eight.

Result of the enumeration (derived in this file and
cross-checked against an independent oracle in the
tests): the 256 sequences collapse to exactly EIGHT
distinct functions on the frozen domain (lowercase
two-word strings, single space):

  identity, reverse-chars, reverse-words,
  reverse-each-word, and each of those four with
  upper-case applied.

Scope of that claim, in the same sentence as the claim:
BOTH the count (eight) and the membership are invariant
between depth 3 (Cycle 47) and depth 4 over THIS wider
operation set -- a contrast with the three-operation
set, where depth 4 kept the count (six) but rotated the
membership (Cycle 48). The reason, scoped to this set:
reverse-each-word is itself a primitive here, so a
single reversal step can already realise any of the
four reversal group elements, and an even number of
reversal steps can also realise all four (products of
two distinct reversals give the third, pairs give the
identity); upper commutes with every reversal and is
idempotent, so case contributes only upper-or-not.
The full partition is the enumeration, not the hand
argument, and the tests recompute it from scratch.

Evidence can identify the FUNCTION but never the
sequence: distinct sequences in one class are the same
function on every input in the frozen domain (scope:
lowercase two-word strings, single space). Claims are
about functions.

Families:

- disc-<fn> (eight families): the true function is one
  of the eight; evidence is two generic episodes
  (asymmetric word lengths, all-distinct letters) whose
  outputs differ under all eight functions, so the
  evidence discriminates the function fully (scope:
  generic episodes as constructed here).
- nondisc-disagree: evidence is a single symmetric
  episode (two copies of one palindromic word, mapped
  to their upper form when the true function carries
  upper, or left unchanged when it does not). The four
  same-case functions survive and they disagree on a
  generic query, so a correct solver abstains (scope:
  generic queries).
- nondisc-agree: the same weak evidence, but the query
  is the symmetric string itself, on which every
  surviving function agrees, so every item is answered
  correctly. (Disclosed: in this family the query IS
  the evidence input, so it measures the agreement /
  abstention logic, not transfer to a new input.)

Rules carried from Cycles 47-48, applied from the
start: the generator validates its seed (exact
non-empty str; aliased non-str seeds raise instead of
silently colliding), and its construction check
validates FUNCTION_CLASSES against the enumerated
partition instead of only counting functions.

This file was written and sha256-hashed BEFORE any
Cycle 49 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-49.md and pinned in the tests.
If the hash there does not match this file, the
Cycle 49 numbers are void. DO NOT EDIT.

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


def _rev_each(s):
    return " ".join(w[::-1] for w in s.split(" "))


_OPS = {"R": _rev_chars, "W": _rev_words, "U": _upper, "V": _rev_each}

# The eight function classes, named by effect. Each
# entry lists every depth-4 sequence realising it,
# derived by enumeration over probe inputs (see
# _all_functions) and cross-checked in the tests
# against an independent oracle partition.
FUNCTION_CLASSES = {
    "identity": ('RRRR', 'RRWW', 'RRVV', 'RWRW', 'RWWR', 'RVRV', 'RVVR', 'WRRW', 'WRWR', 'WWRR', 'WWWW', 'WWVV', 'WVWV', 'WVVW', 'VRRV', 'VRVR', 'VWWV', 'VWVW', 'VVRR', 'VVWW', 'VVVV'),
    "rev-chars": ('RRWV', 'RRVW', 'RWRV', 'RWVR', 'RVRW', 'RVWR', 'WRRV', 'WRVR', 'WWWV', 'WWVW', 'WVRR', 'WVWW', 'WVVV', 'VRRW', 'VRWR', 'VWRR', 'VWWW', 'VWVV', 'VVWV', 'VVVW'),
    "rev-words": ('RRRV', 'RRVR', 'RWWV', 'RWVW', 'RVRR', 'RVWW', 'RVVV', 'WRWV', 'WRVW', 'WWRV', 'WWVR', 'WVRW', 'WVWR', 'VRRR', 'VRWW', 'VRVV', 'VWRW', 'VWWR', 'VVRV', 'VVVR'),
    "rev-each": ('RRRW', 'RRWR', 'RWRR', 'RWWW', 'RWVV', 'RVWV', 'RVVW', 'WRRR', 'WRWW', 'WRVV', 'WWRW', 'WWWR', 'WVRV', 'WVVR', 'VRWV', 'VRVW', 'VWRV', 'VWVR', 'VVRW', 'VVWR'),
    "upper": ('RRUU', 'RWUV', 'RWVU', 'RURU', 'RUWV', 'RUUR', 'RUVW', 'RVWU', 'RVUW', 'WRUV', 'WRVU', 'WWUU', 'WURV', 'WUWU', 'WUUW', 'WUVR', 'WVRU', 'WVUR', 'URRU', 'URWV', 'URUR', 'URVW', 'UWRV', 'UWWU', 'UWUW', 'UWVR', 'UURR', 'UUWW', 'UUUU', 'UUVV', 'UVRW', 'UVWR', 'UVUV', 'UVVU', 'VRWU', 'VRUW', 'VWRU', 'VWUR', 'VURW', 'VUWR', 'VUUV', 'VUVU', 'VVUU'),
    "upper-rev-chars": ('RRRU', 'RRUR', 'RWWU', 'RWUW', 'RURR', 'RUWW', 'RUUU', 'RUVV', 'RVUV', 'RVVU', 'WRWU', 'WRUW', 'WWRU', 'WWUR', 'WURW', 'WUWR', 'WUUV', 'WUVU', 'WVUU', 'URRR', 'URWW', 'URUU', 'URVV', 'UWRW', 'UWWR', 'UWUV', 'UWVU', 'UURU', 'UUWV', 'UUUR', 'UUVW', 'UVRV', 'UVWU', 'UVUW', 'UVVR', 'VRUV', 'VRVU', 'VWUU', 'VURV', 'VUWU', 'VUUW', 'VUVR', 'VVRU', 'VVUR'),
    "upper-rev-words": ('RRWU', 'RRUW', 'RWRU', 'RWUR', 'RURW', 'RUWR', 'RUUV', 'RUVU', 'RVUU', 'WRRU', 'WRUR', 'WWWU', 'WWUW', 'WURR', 'WUWW', 'WUUU', 'WUVV', 'WVUV', 'WVVU', 'URRW', 'URWR', 'URUV', 'URVU', 'UWRR', 'UWWW', 'UWUU', 'UWVV', 'UURV', 'UUWU', 'UUUW', 'UUVR', 'UVRU', 'UVWV', 'UVUR', 'UVVW', 'VRUU', 'VWUV', 'VWVU', 'VURU', 'VUWV', 'VUUR', 'VUVW', 'VVWU', 'VVUW'),
    "upper-rev-each": ('RRUV', 'RRVU', 'RWUU', 'RURV', 'RUWU', 'RUUW', 'RUVR', 'RVRU', 'RVUR', 'WRUU', 'WWUV', 'WWVU', 'WURU', 'WUWV', 'WUUR', 'WUVW', 'WVWU', 'WVUW', 'URRV', 'URWU', 'URUW', 'URVR', 'UWRU', 'UWWV', 'UWUR', 'UWVW', 'UURW', 'UUWR', 'UUUV', 'UUVU', 'UVRR', 'UVWW', 'UVUU', 'UVVV', 'VRRU', 'VRUR', 'VWWU', 'VWUW', 'VURR', 'VUWW', 'VUUU', 'VUVV', 'VVUV', 'VVVU'),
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
    for seq in itertools.product("RWUV", repeat=4):
        key = tuple(_apply_seq(seq, p) for p in probes)
        seen.setdefault(key, "".join(seq))
    return seen


def _partition():
    """Full partition of the 256 sequences by effect on
    probe inputs, as sets of sequence strings."""
    probes = ("ab cde", "fgh ij", "kl mno")
    part = {}
    for seq in itertools.product("RWUV", repeat=4):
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


def generate_heldout49(seed: str, count_per_family: int = 20) -> tuple:
    """Ten families for Cycle 49: eight discriminating,
    one nondiscriminating-disagree, one nondisc-agree."""
    _check_count(count_per_family)
    _check_seed(seed)
    rng = random.Random(f"cycle49-heldout:{seed}")
    items, seen = [], set()

    # Construction check (not a measurement): the frozen
    # collapse claim in the header must hold on probes,
    # AND the hard-coded FUNCTION_CLASSES must equal the
    # enumerated partition.
    if len(_all_functions()) != 8:
        raise TransferError("depth-4 wide collapse to eight functions failed")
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
        # the four same-case functions it is.
        carries_upper = rng.random() < 0.5
        pool = [fn for fn in FUNCTION_CLASSES
                if fn.startswith("upper")]
        if not carries_upper:
            pool = ["identity", "rev-chars", "rev-words", "rev-each"]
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
