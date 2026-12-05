"""Frozen generators for Cycle 47 -- depth-3 compositions
over a wider operation set.

Cycle 46 ran depth-3 over three operations (27 sequences,
six distinct functions). Cycle 47 widens the operation
set to FOUR: reverse-chars (R), reverse-words (W),
upper-case (U), and reverse-each-word (V: reverse the
characters inside each word, word order unchanged).
Depth-3 sequences: 4**3 = 64.

On the frozen domain (lowercase two-word strings, single
space) those 64 sequences collapse to exactly EIGHT
distinct functions (derived by sequence enumeration in
this file and cross-checked against an independent
oracle in the tests):

  identity, reverse-chars, reverse-words,
  reverse-each-word, and each of those four with
  upper-case applied.

Two facts are new at this width:

- The identity is now reachable at depth 3 (for example
  R then W then V): a depth-3 program can do nothing at
  all, and evidence must be able to identify it.
- Reverse-each-word equals reverse-words followed by
  reverse-chars (on this domain), so the reversal part
  of any sequence is one of four group elements; upper
  commutes with every reversal and is idempotent, so
  case contributes only upper-or-not. 4 x 2 = 8.

Evidence can identify the FUNCTION but never the
sequence: distinct sequences in one class are the same
function on every input. Claims are about functions.

Families:

- disc-<fn> (eight families): the true function is one
  of the eight; evidence is two generic episodes
  (asymmetric word lengths, all-distinct letters) whose
  outputs differ under all eight functions, so the
  evidence discriminates the function fully.
- nondisc-disagree: evidence is a single symmetric
  episode (two copies of one palindromic word, mapped
  to their upper form when the true function carries
  upper, or left unchanged when it does not). The four
  same-case functions survive and they disagree on the
  generic query, so a correct solver abstains.
- nondisc-agree: the same weak evidence, but the query
  is the symmetric string itself, on which every
  surviving function agrees, so every item is answered
  correctly.

This file was written and sha256-hashed BEFORE any
Cycle 47 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-47.md and pinned in the tests.
If the hash there does not match this file, the
Cycle 47 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import itertools
import random

from memory.transfer import TransferError


def _check_count(count_per_family):
    if type(count_per_family) is not int or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def _rev_chars(s):
    return s[::-1]


def _rev_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


def _rev_each(s):
    return " ".join(w[::-1] for w in s.split(" "))


_OPS = {"R": _rev_chars, "W": _rev_words, "U": _upper, "V": _rev_each}

# The eight function classes, named by effect. Each entry
# lists every depth-3 sequence realising it, derived by
# enumeration over probe inputs (see _all_functions) and
# cross-checked in the tests against an independent
# oracle partition.
FUNCTION_CLASSES = {
    "identity": ("RWV", "RVW", "WRV", "WVR", "VRW", "VWR"),
    "rev-chars": ("RRR", "RWW", "RVV", "WRW", "WWR", "VRV", "VVR"),
    "rev-words": ("RRW", "RWR", "WRR", "WWW", "WVV", "VWV", "VVW"),
    "rev-each": ("RRV", "RVR", "WWV", "WVW", "VRR", "VWW", "VVV"),
    "upper": ("RRU", "RUR", "WWU", "WUW", "URR", "UWW", "UUU",
              "UVV", "VUV", "VVU"),
    "upper-rev-chars": ("RUU", "URU", "UUR", "WUV", "WVU", "UWV",
                        "UVW", "VWU", "VUW"),
    "upper-rev-words": ("RUV", "RVU", "WUU", "URV", "UWU", "UUW",
                        "UVR", "VRU", "VUR"),
    "upper-rev-each": ("RWU", "RUW", "WRU", "WUR", "URW", "UWR",
                       "UUV", "UVU", "VUU"),
}


def _apply_seq(seq, s):
    for op in seq:
        s = _OPS[op](s)
    return s


def _all_functions():
    """Map each distinct depth-3 function (by its outputs
    on probe inputs) to one representative sequence."""
    probes = ("ab cde", "fgh ij", "kl mno")
    seen = {}
    for seq in itertools.product("RWUV", repeat=3):
        key = tuple(_apply_seq(seq, p) for p in probes)
        seen.setdefault(key, "".join(seq))
    return seen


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


def generate_heldout47(seed: str, count_per_family: int = 20) -> tuple:
    """Ten families for Cycle 47: eight discriminating,
    one nondiscriminating-disagree, one nondisc-agree."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle47-heldout:{seed}")
    items, seen = [], set()

    # Construction check (not a measurement): the frozen
    # collapse claim in the header must hold on probes.
    if len(_all_functions()) != 8:
        raise TransferError("depth-3 wide collapse to eight functions failed")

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
                if fn.startswith("upper") or fn == "upper"]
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
