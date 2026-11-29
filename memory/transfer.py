"""Out-of-distribution transfer measurement (Cycle 34).

What the sealed reuse measurement (memory/reuse.py) proved: lessons
derived from public practice items improve scores on unseen items of
the SAME generator families. Its own solver docstring states the
limit plainly — that is not evidence of transfer to unseen task
types. This module measures the boundary instead of asserting it.

One run scores a naive solver and a lesson-carrying solver on three
tiers, reported separately and never averaged together:

1. in-distribution: a factory generation-2 batch (the reuse tier);
2. shifted: hand-generated items in the same prompt formats as the
   factory families, but with parameters far outside the training
   generations' ranges (operands in the thousands, reversal strings
   around 30 characters, largest lists of 20 values up to 100k,
   sequences with large steps, nth-word lists of 20 words). The
   learned strategies are algorithmic, so if they are genuinely
   learned rules — not memorised ranges — they should still apply;
3. out-of-distribution: prompt formats the solver has no family for
   (modulo, smallest-in-list, word length), plus one trap tier —
   geometric sequences wearing the arithmetic-sequence prompt
   format, where the learned plus-step rule is confidently wrong.

Honest verdict rules, enforced in code:
- transfer is claimed ONLY for a tier whose delta clears the floor;
- an OOD delta of zero is reported as no_transfer, never as a
  regression of the memory system and never folded into a headline
  average that would hide it;
- the geometric trap is reported on its own line: a lesson that
  fires there and scores no better than naive is evidence the rule
  is surface-bound, and that fact is part of the result;
- lessons are derived from the public batch alone; the shifted and
  OOD generators receive no lesson input and derivation receives
  no shifted or OOD item;
- no seed used by any tier appears in the returned report.

Determinism: every generator here is seeded and pure, so two runs
with the same seeds produce identical numbers.
"""

from __future__ import annotations

import random
import string

from eval.factory import generate_batch
from eval.registry import _normalise_answer

from .solver import StrategySolver, classify, derive_lessons

MIN_SHIFTED_DELTA = 0.20

_NOVEL_FAMILIES = ("modulo", "smallest", "word-length")
_WORDS = (
    "alpha bravo charlie delta echo foxtrot golf hotel india juliet "
    "kilo lima mango nectar ocean piano quartz river solar tango "
    "umbra violet walnut xenon yellow zephyr"
).split()


class TransferError(ValueError):
    """Raised when a transfer run cannot be set up honestly."""


def _score_items(solver, items) -> dict:
    """Score one solver on item dicts; per-family and overall."""
    per_family: dict[str, list] = {}
    correct = 0
    for item in items:
        ok = _normalise_answer(solver.solve(item["prompt"])) == (
            _normalise_answer(item["expected"]))
        slot = per_family.setdefault(item["family"], [0, 0])
        slot[1] += 1
        if ok:
            slot[0] += 1
            correct += 1
    n = len(items)
    return {
        "n": n,
        "correct": correct,
        "score": correct / n if n else 0.0,
        "per_family": {
            fam: c / t for fam, (c, t) in sorted(per_family.items())},
        "per_family_correct": {
            fam: c for fam, (c, _) in sorted(per_family.items())},
        "per_family_counts": {
            fam: t for fam, (_, t) in sorted(per_family.items())},
    }


def generate_shifted(seed: str, count_per_family: int = 20) -> tuple:
    """Same prompt formats, parameters far outside training ranges.

    Families covered are exactly the ones lessons can exist for in
    the reuse run: reverse, largest, sequence, nth-word — plus
    arithmetic as a control family whose naive rule is not the
    correct one but which derivation declines on generation-1
    public items (it is absent there), so no lesson should fire.
    """
    if not isinstance(count_per_family, int) or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")
    rng = random.Random(f"transfer-shifted:{seed}")
    items = []

    def add(family, prompt, expected):
        items.append({"id": f"shifted-{family}-{len(items):03d}",
                      "family": family, "prompt": prompt,
                      "expected": expected})

    seen = set()
    while sum(1 for i in items if i["family"] == "reverse") < count_per_family:
        word = "".join(rng.choice(string.ascii_lowercase)
                       for _ in range(rng.randint(25, 35)))
        prompt = f"Reverse the string '{word}'."
        if prompt in seen:
            continue
        seen.add(prompt)
        add("reverse", prompt, word[::-1])
    while sum(1 for i in items if i["family"] == "largest") < count_per_family:
        nums = rng.sample(range(10_000, 99_999), 20)
        prompt = ("What is the largest number in this list: "
                  + ", ".join(str(n) for n in nums) + "?")
        if prompt in seen:
            continue
        seen.add(prompt)
        add("largest", prompt, str(max(nums)))
    for _ in range(count_per_family):
        start = rng.randint(5_000, 50_000)
        step = rng.randint(400, 900)
        terms = [start + step * i for i in range(4)]
        add("sequence",
            "What is the next number in this sequence: "
            + ", ".join(str(t) for t in terms) + ", ...?",
            str(start + step * 4))
    for idx in range(count_per_family):
        chosen = rng.sample(_WORDS, 20)
        # Force the two discriminating edges into every run: k == 1
        # and k == len(words), where the naive zero-indexed rule
        # returns the second word and "" respectively.
        k = (1 if idx == 0 else 20 if idx == 1
             else rng.randint(1, 20))
        add("nth-word",
            f"What is word number {k} in this list: "
            + " ".join(chosen) + "?",
            chosen[k - 1])
    for _ in range(count_per_family):
        a = rng.randint(500, 5_000)
        b = rng.randint(500, 5_000)
        c = rng.randint(50, 99)
        add("arithmetic", f"What is {a} + {b} * {c}?", str(a + b * c))
    return tuple(items)


def generate_ood(seed: str, count_per_family: int = 20) -> tuple:
    """Novel prompt formats, plus the geometric-sequence trap.

    The trap items use the exact arithmetic-sequence prompt format
    with multiplying terms: the solver classifies them as 'sequence',
    so a learned plus-step lesson fires — and is wrong, because the
    true rule is multiply-by-two. They are labelled with their own
    family name here so the report never hides them inside the
    in-family sequence score; classification is the solver's, the
    label is the ground truth about the generating rule.
    """
    if not isinstance(count_per_family, int) or count_per_family < 4:
        raise TransferError("count_per_family must be an int >= 4")
    rng = random.Random(f"transfer-ood:{seed}")
    items = []
    seen = set()

    def add(family, prompt, expected):
        if prompt in seen:
            return False
        seen.add(prompt)
        items.append({"id": f"ood-{family}-{len(items):03d}",
                      "family": family, "prompt": prompt,
                      "expected": expected})
        return True

    def fill(family, make):
        made, attempts = 0, 0
        while made < count_per_family:
            attempts += 1
            if attempts > count_per_family * 100:
                raise TransferError(
                    f"could not generate enough unique {family} prompts")
            if add(family, *make()):
                made += 1

    def make_modulo():
        a = rng.randint(50, 5_000)
        b = rng.randint(7, 99)
        return f"What is {a} mod {b}?", str(a % b)

    def make_smallest():
        nums = rng.sample(range(1, 9_999), 12)
        return ("What is the smallest number in this list: "
                + ", ".join(str(n) for n in nums) + "?",
                str(min(nums)))

    def make_word_length():
        word = "".join(rng.choice(string.ascii_lowercase)
                       for _ in range(rng.randint(4, 15)))
        return (f"How many letters are in the word '{word}'?",
                str(len(word)))

    def make_geometric():
        # Five terms and a ratio of 2 or 3: four terms from a small
        # start set cannot yield 20 unique prompts.
        start = rng.randint(1, 30)
        ratio = rng.choice((2, 3))
        terms = [start * (ratio ** i) for i in range(5)]
        return ("What is the next number in this sequence: "
                + ", ".join(str(t) for t in terms) + ", ...?",
                str(start * ratio ** 5))

    fill("modulo", make_modulo)
    fill("smallest", make_smallest)
    fill("word-length", make_word_length)
    fill("geometric-sequence", make_geometric)
    return tuple(items)


def run_transfer_measurement(*, public_seed, sealed_seed, shifted_seed,
                             ood_seed, public_count=100, sealed_count=100,
                             per_family=20) -> dict:
    """Measure lesson transfer across the three tiers. See docstring.

    Lessons come from the public batch alone, as plain lesson dicts
    scored through lessons_override — this measures the strategies
    themselves, so it deliberately does not re-run the signed gate
    machinery that reuse.py already covers. The lesson list is
    frozen before any tier is scored: no gating, filtering or
    re-rolling is done on tier results, so the tiers stay held-out
    rather than becoming a selection set. Absolute scores are
    reported alongside deltas, because a correct algorithmic rule
    scores 100% at any scale — the shifted tier tests range
    memorisation, not rule invention.
    """
    public_batch = generate_batch(public_seed, 1, public_count)
    sealed_batch = generate_batch(sealed_seed, 2, sealed_count)
    public_items = [{"id": it.item_id, "prompt": it.prompt,
                     "expected": it.expected} for it in public_batch]
    sealed_items = [{"id": it.item_id, "family": it.family,
                     "prompt": it.prompt, "expected": it.expected}
                    for it in sealed_batch]
    shifted_items = list(generate_shifted(shifted_seed, per_family))
    ood_items = list(generate_ood(ood_seed, per_family))

    public_prompts = {it["prompt"] for it in public_items}
    for label, tier in (("sealed", sealed_items),
                        ("shifted", shifted_items),
                        ("ood", ood_items)):
        prompts = [it["prompt"] for it in tier]
        if len(prompts) != len(set(prompts)):
            raise TransferError(f"duplicate prompts inside the {label} tier")
        overlap = public_prompts & set(prompts)
        if overlap:
            raise TransferError(f"public and {label} tiers share prompts")
    # Format guards: a shifted item that does not classify to its
    # own family is a generator bug, and scoring it would read as
    # no-transfer. A novel OOD item that DOES classify is not novel.
    for item in shifted_items:
        if classify(item["prompt"]) != item["family"]:
            raise TransferError(
                f"shifted item does not classify as {item['family']}")
    for item in ood_items:
        found = classify(item["prompt"])
        if item["family"] == "geometric-sequence":
            if found != "sequence":
                raise TransferError("geometric trap item lost its disguise")
        elif found is not None:
            raise TransferError(
                f"novel OOD item classifies as {found}; not novel")

    derived = derive_lessons(public_items)
    lessons = [{"domain": les["domain"], "kind": les["kind"],
                "content": les["content"],
                "id": f"lesson-{les['family']}"}
               for les in derived["lessons"]]

    naive = StrategySolver()
    with_lessons = StrategySolver(lessons_override=lessons)
    empty = StrategySolver(lessons_override=[])

    tiers = {}
    for label, tier_items in (("in_distribution", sealed_items),
                              ("shifted", shifted_items),
                              ("ood", ood_items)):
        before = _score_items(naive, tier_items)
        after = _score_items(with_lessons, tier_items)
        control = _score_items(empty, tier_items)
        tiers[label] = {
            "before": before, "after": after,
            "delta": after["score"] - before["score"],
            # Per-family exact counts, not just the aggregate: an
            # aggregate match can mask a +1/-1 flip between families.
            "control_matches_baseline": (
                control["per_family_correct"]
                == before["per_family_correct"]),
        }

    novel = [it for it in ood_items if it["family"] in _NOVEL_FAMILIES]
    trap = [it for it in ood_items if it["family"] == "geometric-sequence"]
    novel_before = _score_items(naive, novel)
    novel_after = _score_items(with_lessons, novel)
    trap_before = _score_items(naive, trap)
    trap_after = _score_items(with_lessons, trap)

    shifted_delta = tiers["shifted"]["delta"]
    ood_delta = novel_after["score"] - novel_before["score"]
    controls_ok = all(t["control_matches_baseline"] for t in tiers.values())
    return {
        "tiers": tiers,
        "lesson_families": sorted(les["family"]
                                  for les in derived["lessons"]),
        "derivation_audit": derived["audit"],
        "novel_families": {"before": novel_before, "after": novel_after,
                           "delta": ood_delta},
        "geometric_trap": {"before": trap_before, "after": trap_after,
                           "delta": trap_after["score"]
                           - trap_before["score"]},
        "controls_ok": controls_ok,
        "shifted_transfer": bool(shifted_delta >= MIN_SHIFTED_DELTA),
        "ood_transfer": bool(ood_delta > 1e-9),
        "claim": (
            "within_family_transfer_only"
            if shifted_delta >= MIN_SHIFTED_DELTA and ood_delta <= 1e-9
            else "see_tier_deltas"),
        "passed": bool(
            tiers["in_distribution"]["delta"] > 0
            and shifted_delta >= MIN_SHIFTED_DELTA
            and ood_delta <= 1e-9
            and trap_after["score"] <= trap_before["score"] + 1e-9
            and controls_ok),
    }
