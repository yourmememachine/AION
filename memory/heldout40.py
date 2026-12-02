"""Frozen generators for Cycle 40.

Cycle 40 asks whether the diagnostics instrument can be
extended to the cubic regime it abstained on in Cycle 39,
without regressing any earlier family and without losing
its abstention boundary. Parameter ranges for the new
cubic family are far outside the Cycle 39 cubic ranges
(memory/heldout39.py: intercepts +/-10,000, cubic
coefficient magnitude at most 12, lengths 7-10):

- new-cubic: intercepts of magnitude [1e6, 1e9], linear
  coefficients of magnitude [1000, 50000], quadratic
  coefficients of magnitude [100, 900], cubic coefficients
  of magnitude [20, 90], lengths 9-12. Constant NON-ZERO
  third difference, non-constant second difference.
- abstain-quartic: constant NON-ZERO fourth difference,
  non-constant third difference -- one regime beyond the
  extended instrument; abstention only.
- abstain-near-miss-cubic: a cubic sequence with exactly
  one interior term perturbed, so no exact regime holds;
  abstention only.
- abstain-unstructured: deterministic pseudo-random terms
  verified at generation time to satisfy no additive,
  multiplicative, quadratic or cubic regime; abstention
  only.

This file was written and sha256-hashed BEFORE any
Cycle 40 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-40.md. If the hash there does not
match this file, the Cycle 40 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random
from fractions import Fraction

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


def _has_any_regime(seq):
    diffs = _diffs(seq)
    second = _diffs(diffs)
    third = _diffs(second)
    if len(set(diffs)) == 1:
        return True
    if all(x != 0 for x in seq[:-1]) and len(
            {Fraction(y, x) for x, y in zip(seq, seq[1:])}) == 1:
        return True
    if len(set(second)) == 1:
        return True
    if len(set(third)) == 1:
        return True
    return False


def generate_heldout40(seed: str, count_per_family: int = 20) -> tuple:
    """Four families for Cycle 40: one new regime, three abstentions."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle40-heldout:{seed}")
    items, seen = [], set()

    def signed(mag_lo, mag_hi):
        return rng.choice([-1, 1]) * rng.randint(mag_lo, mag_hi)

    def make_cubic():
        while True:
            a = signed(1_000_000, 1_000_000_000)
            b = signed(1_000, 50_000)
            c = signed(100, 900)
            d = signed(20, 90)
            n = rng.randint(9, 12)
            seq = [a + b * i + c * i * i + d * i ** 3 for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) == 1 and third[0] != 0 and \
                    len(set(second)) > 1 and len(set(diffs)) > 1:
                return seq, a + b * n + c * n * n + d * n ** 3

    def make_quartic():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            d = signed(5, 60)
            e = signed(3, 30)
            n = rng.randint(9, 12)
            seq = [a + b * i + c * i * i + d * i ** 3 + e * i ** 4
                   for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            fourth = _diffs(third)
            if len(set(fourth)) == 1 and fourth[0] != 0 and \
                    len(set(third)) > 1 and len(set(second)) > 1:
                return seq, None

    def make_near_miss_cubic():
        while True:
            a = rng.randint(-10_000, 10_000)
            b = rng.randint(-500, 500)
            c = rng.randint(-60, 60)
            d = rng.choice([s for s in range(-12, 13) if s != 0])
            n = rng.randint(9, 12)
            seq = [a + b * i + c * i * i + d * i ** 3 for i in range(n)]
            pos = rng.randint(1, n - 2)
            seq[pos] += rng.choice([s for s in range(-97, 98) if s != 0])
            if not _has_any_regime(seq):
                return seq, None

    def make_unstructured():
        while True:
            n = rng.randint(9, 12)
            seq = [rng.randint(-1_000_000, 1_000_000) for _ in range(n)]
            if not _has_any_regime(seq):
                return seq, None

    makers = (
        ("new-cubic", make_cubic),
        ("abstain-quartic", make_quartic),
        ("abstain-near-miss-cubic", make_near_miss_cubic),
        ("abstain-unstructured", make_unstructured),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
