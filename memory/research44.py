"""Cycle 44 -- counterfactual evidence-swap measurement.

Question carried forward from the Cycle 36-43 review:
before any broader claim that the solvers "learned the
convention", run the counterfactual swap test. Cycles 42
and 43 measured each evidence direction on separate
families. This cycle holds the query fixed and swaps only
the evidence: the same query, the same evidence sources,
labelled by the rival candidate instead.

Pre-registered claims, written before the first run
(frozen generators, memory/heldout44.py):

- arith-swap: every pair follows BOTH evidence sets --
  the answer under evidence_a is expected_a and under
  evidence_b is expected_b, so every pair flips.
- string-swap: the same, across rotating candidate pairs.
- Order invariance: reversing the episode order of either
  evidence set never changes any answer.
- No-evidence control: solving any pooled query with
  empty evidence answers ZERO items.
- Contradictory control: an evidence set mixing the two
  rival labels for the same source answers ZERO items
  (no candidate survives, so abstention is required).

Scope: this measures the two existing solvers
(solve_expression42, solve_string43) unchanged. It does
not claim the evidence-free case improves, and it does
not by itself change the settled overall score -- that
call belongs to the external seats.
"""

from __future__ import annotations

from .heldout44 import generate_heldout44
from .research42 import solve_expression42
from .research43 import solve_string43


def _solve(domain, evidence, query):
    if domain == "arith-swap":
        return solve_expression42(query, evidence)
    return solve_string43(list(evidence), query)


def measure44(seeds=(4401, 4402, 4403), per_family=20):
    # Harness inputs are validated, not silently absorbed
    # (hunt F-B3): a string "seeds" value would otherwise be
    # iterated character by character and report claims.
    if isinstance(seeds, (str, bytes)) or not isinstance(
            seeds, (tuple, list)):
        raise TypeError("seeds must be a tuple or list")
    if type(per_family) is not int or per_family < 1:
        raise ValueError("per_family must be an exact int >= 1")
    pooled = {}
    seen = set()
    duplicates = 0
    stats = {}
    for fam in ("arith-swap", "string-swap"):
        stats[fam] = {"total": 0, "follow_a": 0, "follow_b": 0,
                      "flips": 0, "order_ok": 0,
                      "no_evidence_answered": 0,
                      "contradictory_answered": 0}
    for seed in seeds:
        data = generate_heldout44(seed, per_family=per_family)
        for fam, items in data.items():
            row = stats[fam]
            for item in items:
                key = (fam, item["query"],
                       tuple(item["evidence_a"]),
                       tuple(item["evidence_b"]))
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                pooled.setdefault(fam, []).append(item)
                row["total"] += 1
                out_a = _solve(fam, item["evidence_a"],
                               item["query"])
                out_b = _solve(fam, item["evidence_b"],
                               item["query"])
                if out_a == item["expected_a"]:
                    row["follow_a"] += 1
                if out_b == item["expected_b"]:
                    row["follow_b"] += 1
                if (out_a == item["expected_a"]
                        and out_b == item["expected_b"]
                        and out_a != out_b):
                    row["flips"] += 1
                rev_a = _solve(fam, tuple(reversed(
                    item["evidence_a"])), item["query"])
                rev_b = _solve(fam, tuple(reversed(
                    item["evidence_b"])), item["query"])
                if rev_a == out_a and rev_b == out_b:
                    row["order_ok"] += 1
                if _solve(fam, (), item["query"]) is not None:
                    row["no_evidence_answered"] += 1
                mixed = (item["evidence_a"][0],
                         item["evidence_b"][0])
                if _solve(fam, mixed, item["query"]) is not None:
                    row["contradictory_answered"] += 1
    expected_total = len(seeds) * per_family
    empty = {"total": 0, "follow_a": 0, "follow_b": 0,
             "flips": 0, "order_ok": 0}
    claims = {
        "arith_follows_both_and_flips": bool(
            stats["arith-swap"]["total"] > 0
            and stats["arith-swap"]["follow_a"]
            == stats["arith-swap"]["total"]
            and stats["arith-swap"]["follow_b"]
            == stats["arith-swap"]["total"]
            and stats["arith-swap"]["flips"]
            == stats["arith-swap"]["total"]),
        "string_follows_both_and_flips": bool(
            stats["string-swap"]["total"] > 0
            and stats["string-swap"]["follow_a"]
            == stats["string-swap"]["total"]
            and stats["string-swap"]["follow_b"]
            == stats["string-swap"]["total"]
            and stats["string-swap"]["flips"]
            == stats["string-swap"]["total"]),
        "order_invariant": all(
            stats[f]["order_ok"] == stats[f]["total"] > 0
            for f in stats),
        "no_evidence_silent": all(
            stats[f]["no_evidence_answered"] == 0
            for f in stats),
        "contradictory_silent": all(
            stats[f]["contradictory_answered"] == 0
            for f in stats),
        "pooling_complete": bool(
            duplicates == 0 and all(
                stats[f]["total"] == expected_total
                for f in stats)),
    }
    return {"families": stats, "duplicates_dropped": duplicates,
            "claims": claims,
            "all_claims_hold": all(claims.values())}
