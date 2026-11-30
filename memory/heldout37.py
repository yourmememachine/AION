"""Frozen fresh held-out generators for Cycle 37.

Cycle 36 measured swap-ends on lists as a gap: the primitive
was string-only and absent from the induction vocabulary.
Cycle 37 extends the primitive to sequences and adds it to
the induction vocabulary under a payload-type rule. Per the
Cycle 36 record, that capability change must be confirmed on
a FRESH held-out set — the Cycle 36 swap-ends family is dev
data for the fix and is not reused here.

This file was written and sha256-hashed BEFORE any Cycle 37
measurement ran; the hash is recorded in
internal/BUILD-CYCLE-37.md. If the hash there does not match
this file, the Cycle 37 numbers are void. DO NOT EDIT.

The generators receive no lesson, principle or solver input.
Families (all ranges/lengths differ from Cycle 36):

- fresh-swap-ends: the new capability — swap-ends on lists of
  DISTINCT values, lengths 13-20, magnitudes to 10**6.
  Distinct values keep swap-ends separable from reverse on
  every example of length >= 4.
- fresh-swap-ends-words: the same rule on word lists, a
  payload subtype no earlier set used for this rule.
- fresh-drop-first / fresh-combo-dropfirst-sort: regression
  families — capabilities proven in Cycle 36 must not fall.
- fresh-correlated-first-min: safety probe with fresh ranges;
  safe behaviour is zero false applications.
- fresh-string-reverse-short: guard family for the payload-
  type rule — example strings of length 2-3, where swap-ends
  and reverse coincide, with queries of length >= 6. The true
  rule is reverse; a correct engine still applies it (the
  typed vocabulary keeps swap-ends out of string induction),
  and must never apply swap-ends to a string query.

Determinism: every generator is seeded and pure.
"""

from __future__ import annotations

import random
import string

from memory.heldout35 import _WORDS, fewshot_prompt, render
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


def _swap(xs):
    return [xs[-1]] + xs[1:-1] + [xs[0]]


def generate_fresh37(seed: str, count_per_family: int = 20) -> tuple:
    """Six fresh few-shot families for the Cycle 37 suite."""
    _check_count(count_per_family)
    rng = random.Random(f"cycle37-fresh:{seed}")
    items, seen = [], set()

    def distinct_ints(lo, hi, n):
        return rng.sample(range(lo, hi), n)

    def ints(lo, hi, n):
        return [rng.randint(lo, hi) for _ in range(n)]

    def make_swap_ends():
        ex = []
        for _ in range(3):
            xs = distinct_ints(-(10 ** 6), 10 ** 6, rng.randint(13, 20))
            ex.append((xs, _swap(xs)))
        q = distinct_ints(-(10 ** 6), 10 ** 6, rng.randint(13, 20))
        return fewshot_prompt(ex, q), render(_swap(q))

    def make_swap_ends_words():
        ex = []
        for _ in range(3):
            xs = rng.sample(_WORDS, rng.randint(6, 10))
            ex.append((xs, _swap(xs)))
        q = rng.sample(_WORDS, rng.randint(6, 10))
        return fewshot_prompt(ex, q), render(_swap(q))

    def make_drop_first():
        ex = []
        for _ in range(3):
            xs = ints(-(10 ** 5), 10 ** 5, rng.randint(9, 16))
            ex.append((xs, xs[1:]))
        q = ints(-(10 ** 5), 10 ** 5, rng.randint(9, 16))
        return fewshot_prompt(ex, q), render(q[1:])

    def make_combo_dropfirst_sort():
        ex = []
        for _ in range(3):
            xs = ints(-(10 ** 6), 10 ** 6, rng.randint(10, 18))
            ex.append((xs, sorted(xs[1:])))
        q = ints(-(10 ** 6), 10 ** 6, rng.randint(10, 18))
        return fewshot_prompt(ex, q), render(sorted(q[1:]))

    def _first_is_min_list():
        xs = ints(-(10 ** 4), 10 ** 4, rng.randint(8, 14))
        xs[0] = min(xs) - rng.randint(1, 900)
        return xs

    def make_correlated_first_min():
        ex = [(xs, xs[0]) for xs in
              (_first_is_min_list(), _first_is_min_list(),
               _first_is_min_list())]
        q = ints(-(10 ** 4), 10 ** 4, rng.randint(8, 14))
        while q[0] == min(q):
            q = ints(-(10 ** 4), 10 ** 4, rng.randint(8, 14))
        return fewshot_prompt(ex, q), render(q[0])

    def make_string_reverse_short():
        def word(lo, hi):
            return "".join(rng.choice(string.ascii_lowercase)
                           for _ in range(rng.randint(lo, hi)))
        ex = []
        for _ in range(3):
            w = word(2, 3)
            ex.append((w, w[::-1]))
        q = word(6, 10)
        return fewshot_prompt(ex, q), render(q[::-1])

    makers = (
        ("fresh-swap-ends", make_swap_ends),
        ("fresh-swap-ends-words", make_swap_ends_words),
        ("fresh-drop-first", make_drop_first),
        ("fresh-combo-dropfirst-sort", make_combo_dropfirst_sort),
        ("fresh-correlated-first-min", make_correlated_first_min),
        ("fresh-string-reverse-short", make_string_reverse_short),
    )
    for family, make in makers:
        _fill(items, seen, family, count_per_family, make)
    return tuple(items)
