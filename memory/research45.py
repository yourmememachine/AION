"""Cycle 45 -- tier calibration report for the Cycle 41 instrument.

Question carried forward from the Cycle 36-43 external
review of Cycle 41: produce a calibration report
(empirical accuracy per tier) and a long-prefix
adversarial family exceeding the HIGH threshold.

The instrument under measurement is predict_next_tiered
(memory/research41.py), used unchanged. Its tiers count
confirming observations inside an identified regime.
Cycle 41 already disclosed, from its bug hunt, that a
vanishing-product trap defeats that count at any length;
this cycle measures it on frozen families instead of
leaving it as a hunt anecdote.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout45.py):

- Genuine calibration: on genuine-cubic, accuracy is
  1.00 within EACH tier present (HIGH, MEDIUM, LOW) --
  the values are genuine continuations at every length,
  so a tier must not be read as a correctness probability
  even here: LOW genuine predictions are also correct.
- Long-trap false confidence: on the two trap families
  pooled, EVERY item tiers HIGH, every item is predicted,
  and accuracy is 0.00 -- so the false-confidence rate
  (confident and wrong / confident) on traps is 1.00.
- Headline: HIGH-tier accuracy is 1.00 on genuine items
  and 0.00 on long-trap items. The same tier therefore
  carries opposite empirical accuracy depending on the
  family, which is the operational meaning of "tiers are
  evidence-strength categories, not calibrated
  probabilities, and not trap resistance".

Scope: this measures the existing tiered instrument
only. It does not change any tier threshold, does not
claim a fix for the trap, and does not by itself change
the settled overall score -- that call belongs to the
external seats.
"""

from __future__ import annotations

from .heldout45 import generate_heldout45
from .research41 import CONFIDENT_TIERS, predict_next_tiered

TIERS = ("high", "medium", "low")
TRAP_FAMILIES = ("trap-cubic-long", "trap-quad-long")


def _empty_tier():
    # accuracy starts as None, not 0.0: an empty tier has no
    # measured accuracy, and 0.0 would read as a measured
    # failure (hunt 45-B F2).
    return {"n": 0, "correct": 0, "accuracy": None}


def measure45(seeds=("c45-1", "c45-2", "c45-3"), per_family=20):
    if isinstance(seeds, (str, bytes)) or not isinstance(
            seeds, (tuple, list)):
        raise TypeError("seeds must be a tuple or list")
    if type(per_family) is not int or per_family < 4:
        # The frozen generator requires >= 4; the harness must
        # reject below that itself instead of leaking the
        # generator's error type (hunt 45 F1, both hunters).
        raise ValueError("per_family must be an exact int >= 4")
    pooled: dict[str, list] = {}
    seen: set = set()
    duplicates = 0
    for seed in seeds:
        for item in generate_heldout45(seed, per_family):
            key = (item["family"], tuple(item["sequence"]))
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    per_tier: dict[str, dict] = {t: _empty_tier() for t in TIERS}
    per_tier_genuine: dict[str, dict] = {t: _empty_tier() for t in TIERS}
    per_tier_trap: dict[str, dict] = {t: _empty_tier() for t in TIERS}
    for family in sorted(pooled):
        items = pooled[family]
        tiers = {t: _empty_tier() for t in TIERS}
        predicted = correct = confident = confident_correct = 0
        for item in items:
            out = predict_next_tiered(item["sequence"])
            if out is None:
                continue
            value, tier = out
            predicted += 1
            is_correct = value == item["expected"]
            if is_correct:
                correct += 1
            tiers[tier]["n"] += 1
            per_tier[tier]["n"] += 1
            if family == "genuine-cubic":
                per_tier_genuine[tier]["n"] += 1
            if family in TRAP_FAMILIES:
                per_tier_trap[tier]["n"] += 1
            if is_correct:
                tiers[tier]["correct"] += 1
                per_tier[tier]["correct"] += 1
                if family == "genuine-cubic":
                    per_tier_genuine[tier]["correct"] += 1
                if family in TRAP_FAMILIES:
                    per_tier_trap[tier]["correct"] += 1
            if tier in CONFIDENT_TIERS:
                confident += 1
                if is_correct:
                    confident_correct += 1
        for bucket in (tiers, per_tier, per_tier_genuine, per_tier_trap):
            for row in bucket.values():
                row["accuracy"] = (
                    row["correct"] / row["n"] if row["n"] else None)
        families[family] = {
            "n": len(items), "predicted": predicted,
            "correct": correct,
            "accuracy": correct / len(items) if items else 0.0,
            "tiers": tiers, "confident": confident,
            "confident_correct": confident_correct,
            "false_confidence_rate": (
                (confident - confident_correct) / confident
                if confident else None),
        }

    trap_n = sum(families[f]["n"] for f in TRAP_FAMILIES if f in families)
    trap_high = sum(families[f]["tiers"]["high"]["n"]
                    for f in TRAP_FAMILIES if f in families)
    trap_conf = sum(families[f]["confident"]
                    for f in TRAP_FAMILIES if f in families)
    trap_conf_correct = sum(families[f]["confident_correct"]
                            for f in TRAP_FAMILIES if f in families)
    genuine = families.get("genuine-cubic", {})
    expected_total = len(seeds) * per_family
    claims = {
        "genuine_accuracy_per_tier": bool(genuine) and all(
            per_tier_genuine[t]["n"] > 0
            and per_tier_genuine[t]["accuracy"] == 1.0
            for t in TIERS),
        # Abstentions must not hide inside the per-tier claim
        # (hunt 45-A F1): the genuine family is fully predicted.
        "genuine_fully_predicted": bool(genuine) and bool(
            genuine.get("n") and genuine["predicted"] == genuine["n"]),
        "trap_all_high": bool(
            trap_n > 0 and trap_high == trap_n),
        "trap_false_confidence_total": bool(
            trap_conf > 0 and trap_conf_correct == 0),
        # The split claim now checks the trap side itself, not
        # only via the conjunction (hunt 45 F2/F3).
        "high_accuracy_splits_by_family": bool(
            per_tier_genuine["high"]["n"] > 0
            and per_tier_genuine["high"]["accuracy"] == 1.0
            and per_tier_trap["high"]["n"] > 0
            and per_tier_trap["high"]["accuracy"] == 0.0),
        "pooling_complete": bool(
            duplicates == 0 and len(families) == 3 and all(
                families[f]["n"] == expected_total for f in families)),
    }
    return {"families": families, "per_tier": per_tier,
            "per_tier_genuine": per_tier_genuine,
            "per_tier_trap": per_tier_trap,
            "duplicates_dropped": duplicates,
            "claims": claims,
            "all_claims_hold": all(claims.values())}
