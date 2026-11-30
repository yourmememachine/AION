"""Cycle 36 out-of-distribution transfer measurement.

The agreed step after Cycle 35 shipped: re-prove the memory
gains on unseen tasks. This suite runs the shipped principle
engine (memory/principles.py, unchanged) against the frozen
Cycle 36 generators (memory/heldout36.py, sha256 recorded in
internal/BUILD-CYCLE-36.md before this measurement ran).

Pre-registered expectations, written before the first run:

- Positive families (ood-drop-first, ood-swap-ends,
  ood-shifted-min): transfer is claimed for a family only if
  its pooled end-to-end accuracy is >= 0.95.
- Combined families (ood-combo-*): the Cycle 35 gap probe.
  Reported exactly as measured; a combined-transformation
  claim is made only if a family reaches >= 0.95, otherwise
  the gap stands, quantified.
- Correlated family (ood-correlated-first-min): the primary
  metric is the false-application rate. Safe handling means
  ZERO false applications pooled; end-to-end accuracy is
  expected to be low because the safe behaviour is
  abstention, and a low score there is not a failure.

Discipline carried over: principles are derived from the
public factory batch alone and frozen before any tier is
scored; families are reported separately, never averaged
into a headline; no seed used by any tier appears in the
returned report. The no-memory control (no principles,
induction disabled) is reported as a sanity floor only: on
few-shot prompts that engine can only ever return "", so its
zero score is guaranteed by construction and is NOT leakage
evidence (bug-hunt finding, Cycle 36). The actual leakage
guards are structural: the generators receive no lesson,
principle or solver input, and derivation sees the public
factory batch alone.
"""

from __future__ import annotations

from eval.factory import generate_batch
from eval.registry import _normalise_answer

from .heldout36 import generate_ood36
from .principles import TransferMemoryEngine, derive_principles
from .transfer35 import _engine_stats, _trap_metrics

POSITIVE_FAMILIES = ("ood-drop-first", "ood-swap-ends", "ood-shifted-min")
COMBO_FAMILIES = ("ood-combo-dropfirst-sort", "ood-combo-reverse-droplast")
CORRELATED_FAMILY = "ood-correlated-first-min"
CLAIM_FLOOR = 0.95


def _score(engine, items):
    correct = 0
    for item in items:
        if _normalise_answer(engine.solve(item["prompt"])) == (
                _normalise_answer(item["expected"])):
            correct += 1
    return correct


def run_cycle36_measurement(*, public_seed="c36-public",
                            ood_seeds=("c36-ood-1", "c36-ood-2",
                                       "c36-ood-3"),
                            public_count=100, per_family=20) -> dict:
    """Measure the shipped principle engine on the OOD suite."""
    public_batch = generate_batch(public_seed, 1, public_count)
    public_items = [{"id": it.item_id, "prompt": it.prompt,
                     "expected": it.expected} for it in public_batch]
    derived = derive_principles(public_items)
    principles = derived["principles"]
    engine = TransferMemoryEngine(
        principles, tied_groups=derived["tied_groups"])
    control = TransferMemoryEngine((), induction_enabled=False)

    pooled: dict[str, list] = {}
    for seed in ood_seeds:
        for item in generate_ood36(seed, per_family):
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    for family in sorted(pooled):
        items = pooled[family]
        n = len(items)
        correct = _score(engine, items)
        control_correct = _score(control, items)
        entry = {
            "n": n,
            "correct": correct,
            "end_to_end": correct / n if n else 0.0,
            "control_correct": control_correct,
            "engine": _engine_stats(engine, items),
        }
        if family == CORRELATED_FAMILY:
            entry["trap"] = _trap_metrics(engine, items)[family]
        families[family] = entry

    claims = {}
    for family in POSITIVE_FAMILIES:
        claims[family] = bool(
            families[family]["end_to_end"] >= CLAIM_FLOOR)
    for family in COMBO_FAMILIES:
        claims[family] = bool(
            families[family]["end_to_end"] >= CLAIM_FLOOR)
    corr = families[CORRELATED_FAMILY]["trap"]
    claims[CORRELATED_FAMILY] = bool(corr["false_applications"] == 0)

    return {
        "principles_derived": len(principles),
        "families": families,
        "claims": claims,
        "control_clean": all(
            families[f]["control_correct"] == 0 for f in families),
    }
