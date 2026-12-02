"""Frozen generators for Cycle 41.

Cycle 40's review disclosed a limit in the open: at exactly
6 terms, a constant third difference is exact on the observed
points, but a higher-degree sequence can agree on all 6 and
diverge at the 7th -- and the instrument returns a bare int
with no confidence distinction between 6 and 12 terms.
Cycle 41 builds a confidence-tiered wrapper and tests the
tiers against adversarial constructions, not just regimes:

- trap-cubic6: a cubic on indices 0..5 plus a term
  c * i*(i-1)*(i-2)*(i-3)*(i-4)*(i-5), which is ZERO at
  indices 0..5 and non-zero from index 6 on. Only the
  first 6 terms are shown; the expected value is the TRUE
  7th term, which the cubic continuation gets wrong. Any
  predictor that is confident here is over-confident by
  construction. c and the cubic coefficients are drawn so
  the true 7th term differs from the cubic continuation.
- short-cubic: genuine cubics of lengths 6, 7 and 8 (the
  item records its length via the sequence itself). The
  cubic continuation IS correct here; the question is only
  what tier the instrument assigns at each length.
- long-cubic: genuine cubics of lengths 9-12, parameter
  ranges disjoint from Cycle 40's new-cubic (intercepts of
  magnitude [1e3, 1e5] vs [1e6, 1e9]; cubic coefficients of
  magnitude [100, 400] vs [20, 90]). The tiered instrument
  must stay confident and correct here.

This file was written and sha256-hashed BEFORE any
Cycle 41 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-41.md. If the hash there does not
match this file, the Cycle 41 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random

from memory.transfer import TransferError


def _check_count(count_per_family):
    if not isinstance(count_per_family, int) or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def _fill(items, seen, family, count, make):
    made, attempts = 0, 0
    while made < count:
        attempts += 1
        if attempts > count * 500:
            raise TransferError(f"could not generate enough {family} items")
        seq, expected = make()
        key = tuple(seq)
        if key in seen:
            continue
        seen.add(key)
        items.append({"id": f"{family}-{len(items):03d}",
                      "family": family, "sequence": list(seq),
                      "expected": expected})
        made += 1


def _diffs(seq):
    return [y - x for x, y in zip(seq, seq[1:])]


def _cubic(a, b, c, d, i):
    return a + b * i + c * i * i + d * i ** 3


def generate_heldout41(seed: str, count_per_family: int = 20) -> tuple:
    """Three families for Cycle 41: one trap, two genuine cubics."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle41-heldout:{seed}")
    items, seen = [], set()

    def signed(mag_lo, mag_hi):
        return rng.choice([-1, 1]) * rng.randint(mag_lo, mag_hi)

    def make_trap():
        while True:
            a = rng.randint(-10_000, 10_000)
            b = rng.randint(-500, 500)
            c = rng.randint(-60, 60)
            d = rng.choice([s for s in range(-12, 13) if s != 0])
            k = rng.choice([s for s in range(-5, 6) if s != 0])
            seq = [_cubic(a, b, c, d, i) for i in range(6)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) != 1 or third[0] == 0:
                continue
            # True 7th term: cubic value at 6 plus k * 6! = k * 720.
            expected = _cubic(a, b, c, d, 6) + k * 720
            if expected == _cubic(a, b, c, d, 6):
                continue
            return seq, expected

    def make_short():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            d = signed(5, 60)
            n = rng.choice([6, 7, 8])
            seq = [_cubic(a, b, c, d, i) for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) == 1 and third[0] != 0 and \
                    len(set(second)) > 1 and len(set(diffs)) > 1:
                return seq, _cubic(a, b, c, d, n)

    def make_long():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            d = signed(100, 400)
            n = rng.randint(9, 12)
            seq = [_cubic(a, b, c, d, i) for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) == 1 and third[0] != 0 and \
                    len(set(second)) > 1 and len(set(diffs)) > 1:
                return seq, _cubic(a, b, c, d, n)

    makers = (
        ("trap-cubic6", make_trap),
        ("short-cubic", make_short),
        ("long-cubic", make_long),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
