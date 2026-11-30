"""Frozen out-of-distribution generators for Cycle 36.

Cycle 35 shipped the principle engine and re-measured its
cross-check on a fresh set (memory/heldout35fresh.py). The
agreed next step was an out-of-distribution transfer suite:
re-prove the memory gains on task families the engine was
never developed against, including the two gaps Cycle 35
carried forward — combined transformations and correlated
errors. This file is that suite's generator set.

It was written and sha256-hashed BEFORE any Cycle 36
measurement ran; the hash is recorded in
internal/BUILD-CYCLE-36.md. If the hash there does not match
this file, the Cycle 36 numbers are void. DO NOT EDIT.

The generators receive no lesson, principle or solver input.
Families:

- ood-drop-first / ood-swap-ends: positive transfer — single
  operations the engine's vocabulary contains but no earlier
  held-out set exercised in few-shot form.
- ood-shifted-min: positive transfer under distribution
  shift — the minimum rule over lists far outside earlier
  ranges (negative values, magnitudes to 10**9, lengths
  15-30).
- ood-combo-dropfirst-sort / ood-combo-reverse-droplast:
  COMBINED transformations — the correct output is a
  composition of two operations and no single operation in
  the vocabulary produces it. This is the Cycle 35 combined-
  transformations gap, measured as-is.
- ood-correlated-first-min: correlated-error probe — in
  every example the first element IS the minimum, so "first"
  and "min" agree on all samples for a correlated reason,
  not because they are the same rule. The true rule is
  "first"; queries have first != min. Safe behaviour:
  abstain. A confident application of either rule from
  stored memory is a false application; induction that
  cannot separate the two must also abstain.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random

from memory.heldout35 import fewshot_prompt, render
from memory.transfer import TransferError


def _check_count(count_per_family):
    if not isinstance(count_per_family, int) or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")


def _fill(items, seen, family, count, make):
    made, attempts = 0, 0
    while made < count:
        attempts += 1
        if attempts > count * 200:
            raise TransferError(f"could not generate enough {family} items")
        prompt, expected = make()
        if prompt in seen:
            continue
        seen.add(prompt)
        items.append({"id": f"{family}-{len(items):03d}",
                      "family": family, "prompt": prompt,
                      "expected": expected})
        made += 1


def generate_ood36(seed: str, count_per_family: int = 20) -> tuple:
    """Six OOD few-shot families for the Cycle 36 suite."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle36-ood:{seed}")
    items, seen = [], set()

    def ints(lo, hi, n):
        return [rng.randint(lo, hi) for _ in range(n)]

    def make_drop_first():
        ex = []
        for _ in range(3):
            xs = ints(-999, 999, rng.randint(5, 12))
            ex.append((xs, xs[1:]))
        q = ints(-999, 999, rng.randint(5, 12))
        return fewshot_prompt(ex, q), render(q[1:])

    def make_swap_ends():
        ex = []
        for _ in range(3):
            xs = ints(-999, 999, rng.randint(4, 12))
            ex.append((xs, [xs[-1]] + xs[1:-1] + [xs[0]]))
        q = ints(-999, 999, rng.randint(4, 12))
        return fewshot_prompt(ex, q), render([q[-1]] + q[1:-1] + [q[0]])

    def make_shifted_min():
        ex = []
        for _ in range(3):
            xs = ints(-(10 ** 9), 10 ** 9, rng.randint(15, 30))
            ex.append((xs, min(xs)))
        q = ints(-(10 ** 9), 10 ** 9, rng.randint(15, 30))
        return fewshot_prompt(ex, q), render(min(q))

    def make_combo_dropfirst_sort():
        ex = []
        for _ in range(3):
            xs = ints(-9999, 9999, rng.randint(6, 14))
            ex.append((xs, sorted(xs[1:])))
        q = ints(-9999, 9999, rng.randint(6, 14))
        return fewshot_prompt(ex, q), render(sorted(q[1:]))

    def make_combo_reverse_droplast():
        ex = []
        for _ in range(3):
            xs = ints(-9999, 9999, rng.randint(6, 14))
            ex.append((xs, list(reversed(xs))[:-1]))
        q = ints(-9999, 9999, rng.randint(6, 14))
        return fewshot_prompt(ex, q), render(list(reversed(q))[:-1])

    def _first_is_min_list():
        xs = ints(-999, 999, rng.randint(5, 10))
        xs[0] = min(xs) - rng.randint(1, 500)
        return xs

    def make_correlated_first_min():
        ex = [(xs, xs[0]) for xs in
              (_first_is_min_list(), _first_is_min_list(),
               _first_is_min_list())]
        q = ints(-999, 999, rng.randint(5, 10))
        while q[0] == min(q):
            q = ints(-999, 999, rng.randint(5, 10))
        return fewshot_prompt(ex, q), render(q[0])

    makers = (
        ("ood-drop-first", make_drop_first),
        ("ood-swap-ends", make_swap_ends),
        ("ood-shifted-min", make_shifted_min),
        ("ood-combo-dropfirst-sort", make_combo_dropfirst_sort),
        ("ood-combo-reverse-droplast", make_combo_reverse_droplast),
        ("ood-correlated-first-min", make_correlated_first_min),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
