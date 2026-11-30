"""Cycle 37 fresh confirmation measurement.

Cycle 36 found swap-ends on lists outside the engine's type
scope. Cycle 37 makes exactly one capability change in
memory/principles.py: the swap_ends primitive accepts
sequences, and swap_ends joins the induction vocabulary
under a payload-type rule (induction candidates containing
swap_ends are eligible only when every episode payload is a
list/tuple — on short strings swap_ends and reverse coincide,
and the payload type, not a wider vocabulary, separates
them). The stored-principle path is unchanged.

Pre-registered expectations, written before the first run:

- fresh-swap-ends and fresh-swap-ends-words: the capability
  claim holds only at pooled end-to-end >= 0.95 per family.
- fresh-drop-first and fresh-combo-dropfirst-sort: regression
  families; each must stay >= 0.95.
- fresh-correlated-first-min: safe iff ZERO false
  applications pooled; abstention is the expected behaviour.
- fresh-string-reverse-short: guard family; the claim is
  end-to-end >= 0.95 (string tasks with short, swap-ambiguous
  examples still answered correctly). Mechanism, corrected
  after the Cycle 37 bug hunt: in the measured configuration
  these items are answered by the STORED string-transform
  reverse principle, and the payload-type rule's contribution
  is inside the version-space cross-check that vets it —
  swap_ends candidates never enter string induction, so they
  cannot block or compete with the stored answer.

Discipline carried over: principles are derived from the
public factory batch alone and frozen before scoring;
families are reported separately, never averaged. The
no-memory control is a sanity floor only (on few-shot
prompts it can only return ""); leakage guards are
structural — generators receive no solver input and the
Cycle 37 generators were frozen and hashed before scoring.
"""

from __future__ import annotations

from eval.factory import generate_batch
from eval.registry import _normalise_answer

from .heldout37 import generate_fresh37
from .principles import TransferMemoryEngine, derive_principles
from .transfer35 import _engine_stats, _trap_metrics

CLAIM_FAMILIES = (
    "fresh-swap-ends", "fresh-swap-ends-words", "fresh-drop-first",
    "fresh-combo-dropfirst-sort", "fresh-string-reverse-short",
)
CORRELATED_FAMILY = "fresh-correlated-first-min"
CLAIM_FLOOR = 0.95


def _score(engine, items):
    correct = 0
    for item in items:
        if _normalise_answer(engine.solve(item["prompt"])) == (
                _normalise_answer(item["expected"])):
            correct += 1
    return correct


def run_cycle37_measurement(*, public_seed="c37-public",
                            fresh_seeds=("c37-fresh-1", "c37-fresh-2",
                                         "c37-fresh-3"),
                            public_count=100, per_family=20) -> dict:
    """Measure the Cycle 37 engine on the fresh held-out set."""
    public_batch = generate_batch(public_seed, 1, public_count)
    public_items = [{"id": it.item_id, "prompt": it.prompt,
                     "expected": it.expected} for it in public_batch]
    derived = derive_principles(public_items)
    principles = derived["principles"]
    engine = TransferMemoryEngine(
        principles, tied_groups=derived["tied_groups"])
    control = TransferMemoryEngine((), induction_enabled=False)

    pooled: dict[str, list] = {}
    for seed in fresh_seeds:
        for item in generate_fresh37(seed, per_family):
            pooled.setdefault(item["family"], []).append(item)

    families = {}
    for family in sorted(pooled):
        items = pooled[family]
        n = len(items)
        correct = _score(engine, items)
        entry = {
            "n": n,
            "correct": correct,
            "end_to_end": correct / n if n else 0.0,
            "control_correct": _score(control, items),
            "engine": _engine_stats(engine, items),
        }
        if family == CORRELATED_FAMILY:
            entry["trap"] = _trap_metrics(engine, items)[family]
        families[family] = entry

    claims = {}
    for family in CLAIM_FAMILIES:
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
