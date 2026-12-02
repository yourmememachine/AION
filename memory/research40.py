"""Cycle 40 -- extend the instrument to the cubic regime.

Cycle 39 showed the Cycle 38 diagnostics-only predictor
transfers out-of-distribution but abstains on every cubic
sequence: a real regime outside its scope. Cycle 40 builds
predict_next_v2, a NEW instrument that adds exactly one
regime -- constant non-zero third difference (cubic) --
and asks whether the extension is a measured gain or a
regression in disguise.

Design rules, settled before any measurement:

- The Cycle 38 instrument (memory/research38.predict_next)
  is NOT modified. v2 delegates to it first: any sequence
  v1 predicts on, v2 predicts identically. The cubic branch
  is reached only where v1 abstains.
- Cubic branch guards (the Cycle 38 length-3 vacuity lesson
  and the Cycle 39 disclosed LOW, applied):
  * integer-only input, at least 6 terms -- with fewer,
    there are under 3 third differences and "constant
    third difference" is too close to vacuous;
  * third differences constant and NON-ZERO (a zero third
    difference is the quadratic regime, already v1's);
  * second differences NOT constant (same reason);
  * an explicit multiplicative check: constant-ratio
    sequences never enter the cubic branch (Cycle 39 LOW:
    the frozen cubic generator's abstention safety rested
    on ranges, with no explicit ratio check in the code).
- Extrapolation: next first difference = last first
  difference + last second difference + constant third
  difference; prediction = last term + that difference.

Pre-registered claims, written before the first run:

- new-cubic (frozen generators, memory/heldout40.py):
  v2 accuracy >= 0.95, and v2 strictly beats BOTH baselines
  (neither baseline is the cubic hypothesis, so -- per the
  Cycle 38 lesson, stated correctly this time -- the
  strict-beat clause is well-posed here).
- abstain-quartic, abstain-near-miss-cubic,
  abstain-unstructured: ZERO confident predictions from v2.
- No regression: v2 reproduces v1 exactly on the Cycle 39
  families -- accuracy 1.00 preserved on its four
  structured OOD families and zero predictions preserved
  on ood-near-miss -- while on ood-cubic itself v2 now
  predicts; that change of behaviour is the POINT of this
  cycle and is reported separately, never folded into the
  regression claim. This claim is checked in
  tests/test_cycle40_cubic.py, not inside run_research40
  (disclosed in the review record). The claims dict also
  carries one check that was in the code before the first
  run but omitted from this list: v1 abstains on every
  new-cubic item (new-cubic-v1-abstained).

Families are reported separately, never averaged.
"""

from __future__ import annotations

from fractions import Fraction

from .heldout40 import generate_heldout40
from .research38 import predict_next

NEW_FAMILY = "new-cubic"
ABSTAIN_FAMILIES = ("abstain-quartic", "abstain-near-miss-cubic",
                    "abstain-unstructured")
CLAIM_FLOOR = 0.95


def predict_next_v2(values):
    """Next term from diagnostics plus the cubic branch, or None.

    Input is materialised ONCE, before delegation (bug-hunt
    fix: delegating first consumed an iterator, so the cubic
    branch silently saw an empty sequence). Unordered or
    byte-valued containers (set, frozenset, dict, bytes,
    str) are not sequences for this instrument and abstain,
    even though v1 accepts some of them -- a set has no
    order to extrapolate.
    """
    if isinstance(values, (set, frozenset, dict, bytes, bytearray, str)):
        return None
    try:
        vals = list(values)
    except TypeError:
        return None
    base = predict_next(vals)
    if base is not None:
        return base
    if len(vals) < 6:
        return None
    if any(not isinstance(v, int) or isinstance(v, bool) for v in vals):
        return None
    diffs = [b - a for a, b in zip(vals, vals[1:])]
    if len(set(diffs)) == 1:
        return None  # additive/constant: v1's regime, not cubic
    # Explicit multiplicative check (Cycle 39 LOW, applied).
    if all(v != 0 for v in vals[:-1]):
        ratios = {Fraction(b, a) for a, b in zip(vals, vals[1:])}
        if len(ratios) == 1:
            return None  # geometric: v1's regime or its abstention
    second = [b - a for a, b in zip(diffs, diffs[1:])]
    if len(set(second)) == 1:
        return None  # quadratic (incl. zero third difference): v1's
    third = [b - a for a, b in zip(second, second[1:])]
    if len(set(third)) != 1 or third[0] == 0:
        return None
    return vals[-1] + diffs[-1] + second[-1] + third[-1]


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


def run_research40(*, seeds=("c40-1", "c40-2", "c40-3"),
                   per_family=20) -> dict:
    pooled: dict[str, list] = {}
    seen: set = set()
    duplicates_dropped = 0
    for seed in seeds:
        for item in generate_heldout40(seed, per_family):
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
            "v2": _run(predict_next_v2, items),
            "v1": _run(predict_next, items),
            "baseline_last": _run(_baseline_last, items),
            "baseline_additive": _run(_baseline_additive, items),
        }

    entry = families[NEW_FAMILY]
    claims = {
        NEW_FAMILY: bool(entry["v2"]["accuracy"] >= CLAIM_FLOOR),
        f"{NEW_FAMILY}-beats-baselines": bool(
            entry["v2"]["accuracy"] > entry["baseline_last"]["accuracy"]
            and entry["v2"]["accuracy"]
            > entry["baseline_additive"]["accuracy"]),
        f"{NEW_FAMILY}-v1-abstained": bool(
            entry["v1"]["predicted"] == 0),
    }
    for family in ABSTAIN_FAMILIES:
        claims[family] = bool(families[family]["v2"]["predicted"] == 0)

    return {"families": families, "claims": claims,
            "duplicates_dropped": duplicates_dropped,
            "all_claims_hold": all(claims.values())}
