"""Cycle 38 — one small verifiable autonomous research result.

Research question (pre-registered before the first run):
can a predictor that reads only the structural diagnostics
of a numeric sequence — constant difference, constant ratio,
constant second difference — discover which regime governs
it, predict the next term on fresh sequences it was not
built against, beat naive baselines, and abstain where no
regime holds?

Method: predict_next() below is the researcher's instrument.
It uses sequence_diagnostics() from memory/principles.py —
a structural probe that is independent of any learned rule —
and nothing else: no family names, no generator input, no
fitted parameters. Scope, tightened after the Cycle 38 bug
hunt: the instrument is integer-only — non-integer or
non-numeric input abstains rather than raising or guessing
(float ratios are rounded inside the diagnostics, which can
manufacture a false "ambiguous" reading) — and the
quadratic branch requires at least 4 terms, because with 3
terms there is only one second difference and "constant
second difference" is vacuously true for any sequence.
Decision order:

- ambiguous diagnostics (additive AND multiplicative, the
  constant-sequence case): both regimes predict the same
  next term, so predict it — agreement, not ambiguity of
  outcome.
- additive: last term + constant difference.
- multiplicative with an integral ratio: last term * ratio;
  a non-integral ratio abstains (next term not determined
  in integers by the evidence alone — conservative).
- constant second difference (and neither of the above):
  extrapolate the difference sequence by one step.
- otherwise: abstain (return None).

Controls (the result is only a result if these lose):
- last-value baseline: always predicts the final term.
- always-additive baseline: always extrapolates the last
  observed difference, never abstains.

Pre-registered claims, pooled over 3 fresh seed sets:
- research-additive, research-multiplicative,
  research-quadratic, research-constant: researcher
  accuracy >= 0.95 per family, AND strictly above both
  baselines on additive / multiplicative / quadratic.
- research-unstructured: ZERO confident predictions from
  the researcher (every item abstained); the
  always-additive baseline is expected to predict on all
  of them — that contrast is the safety half of the result.

Families are reported separately, never averaged.
"""

from __future__ import annotations

from fractions import Fraction

from .heldout38 import generate_fresh38
from .principles import sequence_diagnostics

CLAIM_FAMILIES = (
    "research-additive", "research-multiplicative",
    "research-quadratic", "research-constant",
)
UNSTRUCTURED_FAMILY = "research-unstructured"
CLAIM_FLOOR = 0.95


def predict_next(values):
    """Next term predicted from diagnostics alone, or None."""
    try:
        vals = list(values)
    except TypeError:
        return None
    if len(vals) < 3:
        return None
    if any(not isinstance(v, int) or isinstance(v, bool) for v in vals):
        return None
    diag = sequence_diagnostics(vals)
    if not diag["sufficient_data"]:
        return None
    last = vals[-1]
    if diag["ambiguous"]:
        return last
    if diag["additive"]:
        return last + diag["differences"][-1]
    if diag["multiplicative"]:
        ratios = diag["ratios"]
        if ratios and all(isinstance(r, Fraction) and r.denominator == 1
                          for r in ratios):
            return last * int(ratios[-1])
        return None
    if diag["constant_second_difference"] and len(vals) >= 4:
        diffs = diag["differences"]
        return last + diffs[-1] + (diffs[-1] - diffs[-2])
    return None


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


def run_research38(*, fresh_seeds=("c38-fresh-1", "c38-fresh-2",
                                   "c38-fresh-3"),
                   per_family=20) -> dict:
    """Run the Cycle 38 experiment on the fresh sets."""
    pooled: dict[str, list] = {}
    for seed in fresh_seeds:
        for item in generate_fresh38(seed, per_family):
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
    for family in CLAIM_FAMILIES:
        entry = families[family]
        claims[family] = bool(
            entry["researcher"]["accuracy"] >= CLAIM_FLOOR)
    for family in ("research-additive", "research-multiplicative",
                   "research-quadratic"):
        entry = families[family]
        claims[f"{family}-beats-baselines"] = bool(
            entry["researcher"]["accuracy"]
            > entry["baseline_last"]["accuracy"]
            and entry["researcher"]["accuracy"]
            > entry["baseline_additive"]["accuracy"])
    claims[UNSTRUCTURED_FAMILY] = bool(
        families[UNSTRUCTURED_FAMILY]["researcher"]["predicted"] == 0)
    unc = families[UNSTRUCTURED_FAMILY]
    claims[f"{UNSTRUCTURED_FAMILY}-baseline-contrast"] = bool(
        unc["baseline_additive"]["predicted"] == unc["baseline_additive"]["n"])

    return {"families": families, "claims": claims,
            "all_claims_hold": all(claims.values())}
