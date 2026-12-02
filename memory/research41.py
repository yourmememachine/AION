"""Cycle 41 -- confidence tiers for the sequence instrument.

Cycle 40 extended the instrument to the cubic regime, and
its review disclosed the limit in the open: at exactly 6
terms a constant third difference is exact on the observed
points, but a higher-degree sequence can agree on all 6
and diverge at the 7th -- and the instrument returned a
bare int with no confidence distinction between 6 and 12
terms. Cycle 41 does not extend scope. It makes the
instrument say how much evidence backs each prediction.

Design rules, settled before any measurement:

- predict_next_v2 (memory/research40.py) and everything
  under it are NOT modified. The tiered wrapper delegates
  to v2 for the VALUE; it only adds a tier.
- The tier is derived from the evidence, not the value:
  identify the governing regime from the sequence itself
  (constant / additive / geometric / quadratic / cubic, by
  finite differences and exact ratios), count the regime's
  free parameters, and set
      confirming = n_terms - parameters
  HIGH if confirming >= 5, MEDIUM if confirming >= 3,
  LOW otherwise. A prediction is CONFIDENT only at HIGH
  or MEDIUM.
- If v2 predicts but no regime explains the sequence,
  or regimes explain it with DIFFERENT continuations
  (v1's ambiguous case), the tier is LOW: an unexplained
  or contested prediction is never confident. Regimes
  that agree on the SAME continuation are not contested:
  the tier then uses the LARGEST parameter count among
  the agreeing regimes (the most conservative reading) —
  constant and additive sequences are nested inside the
  quadratic regime and must not be penalised for that
  agreement (bug-hunt fix, Cycle 41 review F2).
- What a tier is NOT: it counts evidence within the
  identified regime, for the NEXT term only. It is not
  trap resistance. A sequence engineered to sit exactly
  in-regime on every shown term and diverge at the next
  (a vanishing-product term, zero on all shown indices)
  defeats any evidence count at any length — the bug
  hunt demonstrated this at lengths 5-13 across the
  cubic, quadratic and geometric regimes (Cycle 41
  review F1). The frozen trap family tests the one
  length where the regime is barely determined (cubic
  at 6 terms), which is where a tier can still speak;
  beyond that, "high" means "the shown terms strongly
  confirm this regime", never "no trap is possible".
- Tier thresholds were fixed against the frozen
  measurement lengths BEFORE the first run: a cubic at
  lengths 9-12 (Cycle 40's measured regime) has
  confirming 5-8 -> HIGH; at length 6 it has confirming
  2 -> LOW; at 7-8, confirming 3-4 -> MEDIUM.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout41.py):

- trap-cubic6: ZERO confident predictions. Every item is
  constructed so the cubic continuation is wrong at the
  7th term; confidence there is over-confidence by
  construction. (v2's bare predictions on this family are
  reported for contrast -- they are expected to be
  confident-looking and wrong.)
- short-cubic: every prediction is tiered LOW at length
  6 and MEDIUM at lengths 7-8; tiered accuracy (counting
  every item, right or wrong) is 1.00 because these are
  genuine cubics -- the claim is about the TIER, not the
  value.
- long-cubic: every prediction is HIGH tier and correct
  (accuracy 1.00 counting all items).
- No regression: on Cycle 40's families the tiered
  wrapper's VALUE equals v2's value on every item, and
  its confident set on new-cubic (lengths 9-12) is the
  whole family. Checked in tests/test_cycle41_tiers.py,
  not inside run_research41 (Cycle 40 disclosure pattern).

Families are reported separately, never averaged.
"""

from __future__ import annotations

from fractions import Fraction

from .heldout41 import generate_heldout41
from .research40 import predict_next_v2

TIER_HIGH = "high"
TIER_MEDIUM = "medium"
TIER_LOW = "low"
CONFIDENT_TIERS = (TIER_HIGH, TIER_MEDIUM)


def _regimes(vals):
    """Regimes that exactly explain vals, as (name, params, next).

    Non-integer input yields no regimes: the tiered wrapper
    only calls this after v2 has validated the input, but
    the guard keeps the helper safe to call directly
    (bug-hunt fix, Cycle 41 review F6).
    """
    if any(not isinstance(v, int) or isinstance(v, bool) for v in vals):
        return []
    found = []
    n = len(vals)
    diffs = [b - a for a, b in zip(vals, vals[1:])]
    if len(set(vals)) == 1:
        found.append(("constant", 1, vals[-1]))
    if len(set(diffs)) == 1:
        found.append(("additive", 2, vals[-1] + diffs[-1]))
    if all(v != 0 for v in vals[:-1]):
        ratios = {Fraction(b, a) for a, b in zip(vals, vals[1:])}
        if len(ratios) == 1:
            r = next(iter(ratios))
            if r.denominator == 1:
                found.append(("geometric", 2, vals[-1] * int(r)))
    second = [b - a for a, b in zip(diffs, diffs[1:])]
    if len(set(second)) == 1 and n >= 4:
        found.append(("quadratic", 3,
                      vals[-1] + diffs[-1] + second[-1]))
    third = [b - a for a, b in zip(second, second[1:])]
    if len(set(third)) == 1 and third[0] != 0 and n >= 6:
        found.append(("cubic", 4,
                      vals[-1] + diffs[-1] + second[-1] + third[-1]))
    return found


def predict_next_tiered(values):
    """(value, tier) from v2 plus evidence counting, or None.

    The value is exactly v2's; the tier counts how many
    observations confirm the governing regime beyond the
    minimum needed to determine it. LOW means: a value is
    offered, but the evidence is thin, contested, or
    unexplained -- a caller that needs confidence must
    treat LOW as an abstention.
    """
    if isinstance(values, (set, frozenset, dict, bytes, bytearray, str)):
        return None
    try:
        vals = list(values)
    except TypeError:
        return None
    value = predict_next_v2(vals)
    if value is None:
        return None
    regimes = _regimes(vals)
    agreeing = [r for r in regimes if r[2] == value]
    if not agreeing:
        return (value, TIER_LOW)
    # Agreeing regimes share one continuation, so the
    # prediction is uncontested; tier by the most
    # conservative (largest) parameter count among them.
    params = max(r[1] for r in agreeing)
    confirming = len(vals) - params
    if confirming >= 5:
        return (value, TIER_HIGH)
    if confirming >= 3:
        return (value, TIER_MEDIUM)
    return (value, TIER_LOW)


def _run_tiered(items):
    tiers = {TIER_HIGH: 0, TIER_MEDIUM: 0, TIER_LOW: 0}
    confident = confident_correct = correct = predicted = 0
    for item in items:
        out = predict_next_tiered(item["sequence"])
        if out is None:
            continue
        predicted += 1
        value, tier = out
        tiers[tier] += 1
        if item["expected"] is not None and value == item["expected"]:
            correct += 1
        if tier in CONFIDENT_TIERS:
            confident += 1
            if item["expected"] is not None and value == item["expected"]:
                confident_correct += 1
    n = len(items)
    return {"n": n, "predicted": predicted, "correct": correct,
            "accuracy": correct / n if n else 0.0,
            "tiers": tiers, "confident": confident,
            "confident_correct": confident_correct}


def _run_bare(items):
    predicted = correct = 0
    for item in items:
        guess = predict_next_v2(item["sequence"])
        if guess is None:
            continue
        predicted += 1
        if item["expected"] is not None and guess == item["expected"]:
            correct += 1
    n = len(items)
    return {"n": n, "predicted": predicted, "correct": correct,
            "accuracy": correct / n if n else 0.0}


def run_research41(*, seeds=("c41-1", "c41-2", "c41-3"),
                   per_family=20) -> dict:
    pooled: dict[str, list] = {}
    seen: set = set()
    duplicates_dropped = 0
    for seed in seeds:
        for item in generate_heldout41(seed, per_family):
            key = (item["family"], tuple(item["sequence"]))
            if key in seen:
                duplicates_dropped += 1
                continue
            seen.add(key)
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    for family in sorted(pooled):
        items = pooled[family]
        families[family] = {"tiered": _run_tiered(items),
                            "v2": _run_bare(items)}

    short = pooled["short-cubic"]
    short_tiers_ok = True
    for item in short:
        out = predict_next_tiered(item["sequence"])
        if out is None:
            short_tiers_ok = False
            break
        want = TIER_LOW if len(item["sequence"]) == 6 else TIER_MEDIUM
        if out[1] != want:
            short_tiers_ok = False
            break

    claims = {
        "trap-cubic6-no-confident": bool(
            families["trap-cubic6"]["tiered"]["confident"] == 0),
        "short-cubic-tiers-by-length": bool(short_tiers_ok),
        "short-cubic-accuracy": bool(
            families["short-cubic"]["tiered"]["accuracy"] == 1.0),
        "long-cubic-all-high": bool(
            families["long-cubic"]["tiered"]["tiers"][TIER_HIGH]
            == families["long-cubic"]["tiered"]["predicted"]
            and families["long-cubic"]["tiered"]["predicted"] > 0),
        "long-cubic-accuracy": bool(
            families["long-cubic"]["tiered"]["accuracy"] == 1.0),
    }
    return {"families": families, "claims": claims,
            "duplicates_dropped": duplicates_dropped,
            "all_claims_hold": all(claims.values())}
