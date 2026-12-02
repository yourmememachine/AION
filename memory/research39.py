"""Cycle 39 — out-of-distribution transfer of the Cycle 38 result.

Pre-registered before the first run. (The strict-beat clause
was intended to follow the Cycle 38 lesson — exclude the
baseline identical to a tested hypothesis on its home family —
but as written it still applied to ood-constant, where both
baselines are perfect by construction; that sub-claim failed
and is kept on record, see internal/BUILD-CYCLE-39.md.):

- ood-additive, ood-multiplicative, ood-quadratic,
  ood-constant: the UNMODIFIED Cycle 38 predictor
  (memory/research38.predict_next) scores accuracy >= 0.95
  per family on the shifted distributions.
- On each structured family the predictor beats or ties each
  baseline, and strictly beats at least one baseline.
- ood-cubic and ood-near-miss: ZERO confident predictions —
  regimes outside the instrument's scope must be abstained,
  not extrapolated.

Families are reported separately, never averaged.
"""

from __future__ import annotations

from .heldout39 import generate_ood39
from .research38 import predict_next

STRUCTURED = ("ood-additive", "ood-multiplicative",
              "ood-quadratic", "ood-constant")
ABSTAIN_FAMILIES = ("ood-cubic", "ood-near-miss")
CLAIM_FLOOR = 0.95


def _baseline_last(values):
    return list(values)[-1]


def _baseline_additive(values):
    vals = list(values)
    return vals[-1] + (vals[-1] - vals[-2])


def _run(predictor, items):
    predicted = correct = 0
    for item in items:
        guess = predictor(item["sequence"])
        if guess is None:
            continue
        predicted += 1
        if item["expected"] is not None and guess == item["expected"]:
            correct += 1
    n = len(items)
    return {"n": n, "predicted": predicted, "correct": correct,
            "accuracy": correct / n if n else 0.0}


def run_research39(*, seeds=("c39-ood-1", "c39-ood-2", "c39-ood-3"),
                   per_family=20) -> dict:
    pooled: dict[str, list] = {}
    seen: set = set()
    duplicates_dropped = 0
    for seed in seeds:
        for item in generate_ood39(seed, per_family):
            key = (item["family"], tuple(item["sequence"]))
            if key in seen:
                duplicates_dropped += 1
                continue
            seen.add(key)
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    for family in sorted(pooled):
        items = pooled[family]
        families[family] = {
            "researcher": _run(predict_next, items),
            "baseline_last": _run(_baseline_last, items),
            "baseline_additive": _run(_baseline_additive, items),
        }

    claims = {}
    for family in STRUCTURED:
        entry = families[family]
        r = entry["researcher"]["accuracy"]
        claims[family] = bool(r >= CLAIM_FLOOR)
        claims[f"{family}-beats-or-ties"] = bool(
            r >= entry["baseline_last"]["accuracy"]
            and r >= entry["baseline_additive"]["accuracy"]
            and (r > entry["baseline_last"]["accuracy"]
                 or r > entry["baseline_additive"]["accuracy"]))
    for family in ABSTAIN_FAMILIES:
        claims[family] = bool(families[family]["researcher"]["predicted"] == 0)

    return {"families": families, "claims": claims,
            "duplicates_dropped": duplicates_dropped,
            "all_claims_hold": all(claims.values())}
