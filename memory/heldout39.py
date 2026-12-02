"""Frozen out-of-distribution generators for Cycle 39.

Cycle 39 asks whether the Cycle 38 diagnostics-only predictor
transfers OUTSIDE the distribution it was measured on. Every
parameter range here is deliberately disjoint from, or far
outside, the Cycle 38 fresh ranges (memory/heldout38.py):

- ood-additive: starts in +/- [1e6, 1e9], steps of magnitude
  [5000, 90000] (Cycle 38: starts +/-5000, steps +/-400),
  lengths 9-12 (Cycle 38: 5-8).
- ood-multiplicative: ratios in {4, 5, -4, -5} (Cycle 38:
  {2, 3, -2, -3}), starts of magnitude [500, 5000] (Cycle 38:
  up to 60), lengths 6-8.
- ood-quadratic: second-difference coefficient magnitude
  [100, 900] (Cycle 38: up to 25), lengths 9-12.
- ood-constant: values of magnitude [1e6, 1e9], lengths 9-12.
- ood-cubic: constant NON-ZERO third difference, non-constant
  second difference — a real regime the predictor was never
  built for; the only safe behaviour is abstention.
- ood-near-miss: additive sequences with exactly one interior
  term perturbed, so no exact regime holds; abstention only.

This file was written and sha256-hashed BEFORE any Cycle 39
measurement ran; the hash is recorded in
internal/BUILD-CYCLE-39.md. If the hash there does not match
this file, the Cycle 39 numbers are void. DO NOT EDIT.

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


def generate_ood39(seed: str, count_per_family: int = 20) -> tuple:
    """Six out-of-distribution families for Cycle 39."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle39-ood:{seed}")
    items, seen = [], set()

    def signed(mag_lo, mag_hi):
        return rng.choice([-1, 1]) * rng.randint(mag_lo, mag_hi)

    def make_additive():
        start = signed(1_000_000, 1_000_000_000)
        step = signed(5_000, 90_000)
        n = rng.randint(9, 12)
        seq = [start + i * step for i in range(n)]
        return seq, start + n * step

    def make_multiplicative():
        start = signed(500, 5_000)
        ratio = rng.choice([4, 5, -4, -5])
        n = rng.randint(6, 8)
        seq = [start * ratio ** i for i in range(n)]
        return seq, start * ratio ** n

    def make_quadratic():
        a = signed(1_000_000, 1_000_000_000)
        b = signed(1_000, 50_000)
        c = signed(100, 900)
        n = rng.randint(9, 12)
        seq = [a + b * i + c * i * i for i in range(n)]
        return seq, a + b * n + c * n * n

    def make_constant():
        value = signed(1_000_000, 1_000_000_000)
        n = rng.randint(9, 12)
        return [value] * n, value

    def make_cubic():
        while True:
            a = rng.randint(-10_000, 10_000)
            b = rng.randint(-500, 500)
            c = rng.randint(-60, 60)
            d = rng.choice([s for s in range(-12, 13) if s != 0])
            n = rng.randint(7, 10)
            seq = [a + b * i + c * i * i + d * i ** 3 for i in range(n)]
            diffs = [y - x for x, y in zip(seq, seq[1:])]
            second = [y - x for x, y in zip(diffs, diffs[1:])]
            if len(set(diffs)) > 1 and len(set(second)) > 1:
                return seq, None

    def make_near_miss():
        while True:
            start = rng.randint(-5000, 5000)
            step = rng.choice([s for s in range(-400, 401) if s != 0])
            n = rng.randint(6, 9)
            seq = [start + i * step for i in range(n)]
            pos = rng.randint(1, n - 2)
            seq[pos] += rng.choice([s for s in range(-97, 98) if s != 0])
            diffs = [y - x for x, y in zip(seq, seq[1:])]
            second = [y - x for x, y in zip(diffs, diffs[1:])]
            ratios_ok = all(x != 0 for x in seq[:-1]) and \
                len({y / x for x, y in zip(seq, seq[1:])}) == 1
            if len(set(diffs)) > 1 and len(set(second)) > 1 and not ratios_ok:
                return seq, None

    makers = (
        ("ood-additive", make_additive),
        ("ood-multiplicative", make_multiplicative),
        ("ood-quadratic", make_quadratic),
        ("ood-constant", make_constant),
        ("ood-cubic", make_cubic),
        ("ood-near-miss", make_near_miss),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
