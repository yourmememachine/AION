"""Frozen generators for Cycle 46 -- depth-3 compositions.

Carry-forward from the Cycle 36-43 external review:
depth-3 compositions next, pushing the parallel-
candidates / evidence-collapse principle (Cycles 42-44)
one composition level deeper.

Candidate space, by construction: every sequence of
three operations drawn from {reverse-chars, reverse-
words, upper-case} -- 27 sequences. Applied to the frozen
domain (lowercase two-word strings, single space), those
27 sequences collapse to exactly SIX distinct functions:

  seqs RRR,RWW,WRW,WWR        -> reverse-chars
  seqs RRW,RWR,WRR,WWW        -> reverse-words
  seqs RRU,RUR,WWU,WUW,URR,
       UWW,UUU                -> upper
  seqs RUU,URU,UUR            -> upper + reverse-chars
  seqs WUU,UWU,UUW            -> upper + reverse-words
  seqs RWU,RUW,WRU,WUR,
       URW,UWR                -> upper + both reversals

So evidence can identify the FUNCTION but never the
sequence: distinct sequences in one class are the same
function on every input, and no measurement in this
domain could separate them. The claims are therefore
about functions, not sequences -- stated up front, not
discovered after the fact.

Families:

- disc-<fn> (six families): the true function is one of
  the six; evidence is two generic episodes (asymmetric
  word lengths, all-distinct letters), whose outputs
  differ under all six functions, so the evidence
  discriminates the function fully.
- nondisc-disagree: evidence is a single symmetric
  episode (two copies of one palindromic word, mapped
  to their upper form when the true function carries
  upper, or left unchanged when it does not). Many
  functions survive and they disagree on the generic
  query, so a correct solver abstains on every item.
- nondisc-agree: the same weak evidence, but the query
  is the symmetric string itself, on which every
  surviving function agrees, so every item is answered
  correctly.

This file was written and sha256-hashed BEFORE any
Cycle 46 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-46.md. If the hash there does not
match this file, the Cycle 46 numbers are void.
DO NOT EDIT.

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


_OPS = {"R": _rev_chars, "W": _rev_words, "U": _upper}

# The six function classes, named by effect. Each entry
# lists every depth-3 sequence realising it (see header).
FUNCTION_CLASSES = {
    "rev-chars": ("RRR", "RWW", "WRW", "WWR"),
    "rev-words": ("RRW", "RWR", "WRR", "WWW"),
    "upper": ("RRU", "RUR", "WWU", "WUW", "URR", "UWW", "UUU"),
    "upper-rev-chars": ("RUU", "URU", "UUR"),
    "upper-rev-words": ("WUU", "UWU", "UUW"),
    "upper-both": ("RWU", "RUW", "WRU", "WUR", "URW", "UWR"),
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
    for seq in itertools.product("RWU", repeat=3):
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


def generate_heldout46(seed: str, count_per_family: int = 20) -> tuple:
    """Eight families for Cycle 46: six discriminating,
    one nondiscriminating-disagree, one nondisc-agree."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle46-heldout:{seed}")
    items, seen = [], set()

    # Construction check (not a measurement): the frozen
    # collapse claim in the header must hold on probes.
    if len(_all_functions()) != 6:
        raise TransferError("depth-3 collapse to six functions failed")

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
        # the surviving functions it is.
        carries_upper = rng.random() < 0.5
        pool = [fn for fn in FUNCTION_CLASSES
                if fn.startswith("upper") or fn == "upper"]
        if not carries_upper:
            pool = ["rev-chars", "rev-words"]
        seq = rng.choice(FUNCTION_CLASSES[rng.choice(pool)])
        # Symmetric source: two copies of one palindromic
        # word. Reverse-chars fixes a palindrome and
        # reverse-words fixes two identical words, so the
        # episode separates only upper-carrying functions
        # from non-upper ones, nothing finer.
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
