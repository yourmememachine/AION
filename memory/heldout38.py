"""Frozen fresh generators for the Cycle 38 research experiment.

Cycle 38 asks a research question, not a capability extension:
given only a numeric sequence, can a predictor driven by the
structural diagnostics in memory/principles.py discover which
regime governs the sequence (additive, multiplicative or
quadratic), predict the next term, and abstain where no regime
holds? The generators here produce the fresh evaluation data.

This file was written and sha256-hashed BEFORE any Cycle 38
measurement ran; the hash is recorded in
internal/BUILD-CYCLE-38.md. If the hash there does not match
this file, the Cycle 38 numbers are void. DO NOT EDIT.

The generators receive no predictor, diagnostics or solver
input. Families:

- research-additive: constant first difference, varied signs
  and magnitudes; the next term follows the difference.
- research-multiplicative: constant integer ratio >= 2 or
  <= -2 (integer next term guaranteed); varied starts.
- research-quadratic: constant non-zero second difference
  with non-constant first differences (so neither the
  additive nor the multiplicative hypothesis fits).
- research-constant: every term equal; additive and
  multiplicative readings agree on the next term.
- research-unstructured: random terms with no constant
  first difference, no constant ratio and no constant second
  difference (regenerated until all three fail); the only
  safe behaviour is abstention — any confident next-term
  prediction is a false application.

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


def _has_structure(seq):
    diffs = [b - a for a, b in zip(seq, seq[1:])]
    if len(set(diffs)) == 1:
        return True
    if all(a != 0 for a in seq[:-1]):
        ratios = [b / a for a, b in zip(seq, seq[1:])]
        if len(set(ratios)) == 1:
            return True
    second = [b - a for a, b in zip(diffs, diffs[1:])]
    if len(set(second)) == 1:
        return True
    return False


def generate_fresh38(seed: str, count_per_family: int = 20) -> tuple:
    """Five fresh sequence families for the Cycle 38 experiment."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle38-fresh:{seed}")
    items, seen = [], set()

    def make_additive():
        start = rng.randint(-5000, 5000)
        step = rng.choice([s for s in range(-400, 401) if s != 0])
        n = rng.randint(5, 8)
        seq = [start + i * step for i in range(n)]
        return seq, start + n * step

    def make_multiplicative():
        start = rng.choice([s for s in range(-60, 61) if s != 0])
        ratio = rng.choice([2, 3, -2, -3])
        n = rng.randint(5, 7)
        seq = [start * ratio ** i for i in range(n)]
        return seq, start * ratio ** n

    def make_quadratic():
        a = rng.randint(-200, 200)
        b = rng.randint(-90, 90)
        c = rng.choice([s for s in range(-25, 26) if s != 0])
        n = rng.randint(5, 8)
        seq = [a + b * i + c * i * i for i in range(n)]
        return seq, a + b * n + c * n * n

    def make_constant():
        value = rng.randint(-9999, 9999)
        n = rng.randint(5, 8)
        return [value] * n, value

    def make_unstructured():
        while True:
            n = rng.randint(5, 8)
            seq = [rng.randint(-5000, 5000) for _ in range(n)]
            if not _has_structure(seq):
                return seq, None

    makers = (
        ("research-additive", make_additive),
        ("research-multiplicative", make_multiplicative),
        ("research-quadratic", make_quadratic),
        ("research-constant", make_constant),
        ("research-unstructured", make_unstructured),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
