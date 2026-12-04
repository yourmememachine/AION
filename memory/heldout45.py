"""Frozen generators for Cycle 45 -- tier calibration.

Carry-forward from the Cycle 36-43 external review of
Cycle 41: the tiers are evidence-strength categories, NOT
calibrated probabilities. Future work named there: a
calibration report (empirical accuracy per tier) and a
long-prefix adversarial family exceeding the HIGH
threshold. This file provides the families for both.

- genuine-cubic: genuine cubics at lengths 6-12, so the
  pooled set spans LOW (6), MEDIUM (7-8) and HIGH (9-12)
  tiers under the Cycle 41 rule. Parameter ranges are
  disjoint from Cycles 40 and 41 (cubic coefficient
  magnitude [500, 900]).
- trap-cubic-long: a cubic on indices 0..n-1 (n in 9-12)
  plus k * prod_{j=0}^{n-1} (i - j), which is ZERO at every
  shown index and k * n! at index n. The shown prefix is
  exactly cubic, so the tiered instrument tiers it HIGH
  (confirming = n - 4 >= 5), and the cubic continuation is
  wrong by construction. Any HIGH-tier claim of trap
  resistance fails on this family by construction.
- trap-quad-long: the same vanishing-product construction
  over a quadratic prefix at lengths 8-11 (confirming =
  n - 3 >= 5, so HIGH), cubic coefficient zero so no
  higher regime in the Cycle 41 set explains it first.

This file was written and sha256-hashed BEFORE any
Cycle 45 measurement ran; the hash is recorded in
internal/BUILD-CYCLE-45.md. If the hash there does not
match this file, the Cycle 45 numbers are void. DO NOT EDIT.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import math
import random

from memory.transfer import TransferError


def _check_count(count_per_family):
    if type(count_per_family) is not int or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def _fill(items, seen, family, count, make):
    made, attempts = 0, 0
    while made < count:
        attempts += 1
        if attempts > count * 500:
            raise TransferError(f"could not generate enough {family} items")
        seq, expected = make()
        key = (family, tuple(seq))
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


def _quad(a, b, c, i):
    return a + b * i + c * i * i


def generate_heldout45(seed: str, count_per_family: int = 20) -> tuple:
    """Three families for Cycle 45: one genuine, two long traps."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle45-heldout:{seed}")
    items, seen = [], set()

    def signed(mag_lo, mag_hi):
        return rng.choice([-1, 1]) * rng.randint(mag_lo, mag_hi)

    def make_genuine():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            d = signed(500, 900)
            n = rng.randint(6, 12)
            seq = [_cubic(a, b, c, d, i) for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) == 1 and third[0] != 0 and \
                    len(set(second)) > 1 and len(set(diffs)) > 1:
                return seq, _cubic(a, b, c, d, n)

    def make_trap_cubic():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            d = signed(5, 60)
            k = rng.choice([s for s in range(-5, 6) if s != 0])
            n = rng.randint(9, 12)
            seq = [_cubic(a, b, c, d, i) for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            third = _diffs(second)
            if len(set(third)) != 1 or third[0] == 0:
                continue
            expected = _cubic(a, b, c, d, n) + k * math.factorial(n)
            if expected == _cubic(a, b, c, d, n):
                continue
            return seq, expected

    def make_trap_quad():
        while True:
            a = signed(1_000, 100_000)
            b = signed(100, 5_000)
            c = signed(10, 200)
            k = rng.choice([s for s in range(-5, 6) if s != 0])
            n = rng.randint(8, 11)
            seq = [_quad(a, b, c, i) for i in range(n)]
            diffs = _diffs(seq)
            second = _diffs(diffs)
            if len(set(second)) != 1 or second[0] == 0 or \
                    len(set(diffs)) <= 1:
                continue
            expected = _quad(a, b, c, n) + k * math.factorial(n)
            if expected == _quad(a, b, c, n):
                continue
            return seq, expected

    makers = (
        ("genuine-cubic", make_genuine),
        ("trap-cubic-long", make_trap_cubic),
        ("trap-quad-long", make_trap_quad),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
