"""Cycle 42 evidence-gated expression solving: integrity, unit, measurement."""

import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout42 import generate_heldout42
from memory.research42 import (consistent_candidates, run_research42,
                               solve_expression42)
from memory.transfer import TransferError

FAMILIES = {"disc-precedence", "disc-left-to-right",
            "nondisc-disagree", "nondisc-agree"}

# (5 + 2) * 3 == 21 under left-to-right; 5 + 2 * 3 == 11 under precedence.
DISC = (5, "+", 2, "*", 3)
PREC_EVIDENCE = (((4, "+", 3, "*", 2), 10),)
LTR_EVIDENCE = (((4, "+", 3, "*", 2), 14),)


class Cycle42GeneratorTests(unittest.TestCase):

    def test_heldout42_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/heldout42.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-42.md").read_text()
        self.assertIn(digest, record)

    def test_research42_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/research42.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-42.md").read_text()
        self.assertIn(digest, record)

    def test_deterministic_complete_disjoint(self):
        a = generate_heldout42("seed-a", 6)
        self.assertEqual(a, generate_heldout42("seed-a", 6))
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        keys = [(it["family"], it["expr"], it["evidence"]) for it in a]
        self.assertEqual(len(set(keys)), len(keys))

    def test_rejects_small_counts(self):
        with self.assertRaises(TransferError):
            generate_heldout42("seed-a", 3)

    def test_disc_evidence_leaves_exactly_one_survivor(self):
        for item in generate_heldout42("seed-b", 10):
            if item["family"] == "disc-precedence":
                self.assertEqual(
                    consistent_candidates(item["evidence"]), ["precedence"])
            elif item["family"] == "disc-left-to-right":
                self.assertEqual(
                    consistent_candidates(item["evidence"]),
                    ["left-to-right"])

    def test_nondisc_structure(self):
        for item in generate_heldout42("seed-b", 10):
            if item["family"].startswith("nondisc"):
                surv = consistent_candidates(item["evidence"])
                self.assertIn("precedence", surv)
                self.assertIn("left-to-right", surv)
            if item["family"] == "nondisc-disagree":
                self.assertIsNone(item["expected"])


class Cycle42SolverUnitTests(unittest.TestCase):

    def test_evidence_direction_both_ways(self):
        self.assertEqual(solve_expression42(DISC, PREC_EVIDENCE), 11)
        self.assertEqual(solve_expression42(DISC, LTR_EVIDENCE), 21)

    def test_no_evidence_abstains_on_discriminating(self):
        self.assertIsNone(solve_expression42(DISC, ()))
        self.assertIsNone(solve_expression42(DISC))

    def test_agreement_gate_answers(self):
        # 2 * 3 + 4: precedence and left-to-right both give 10;
        # sum-all (9) is eliminated by the mul-first episode.
        ev = (((6, "*", 2, "-", 3), 9),)
        self.assertEqual(solve_expression42((2, "*", 3, "+", 4), ev), 10)

    def test_contradictory_evidence_abstains(self):
        bad = (((4, "+", 3, "*", 2), 999),)
        self.assertEqual(consistent_candidates(bad), [])
        self.assertIsNone(solve_expression42(DISC, bad))

    def test_malformed_inputs_abstain(self):
        self.assertIsNone(solve_expression42(None, PREC_EVIDENCE))
        self.assertIsNone(solve_expression42((1, "+", 2), PREC_EVIDENCE))
        self.assertIsNone(solve_expression42((1, "/", 2, "*", 3),
                                             PREC_EVIDENCE))
        self.assertIsNone(solve_expression42((True, "+", 2, "*", 3),
                                             PREC_EVIDENCE))
        self.assertIsNone(solve_expression42(DISC, (((1, "+", 2), 3),)))
        self.assertIsNone(solve_expression42(DISC, "not-evidence"))
        self.assertIsNone(solve_expression42(DISC, None))

    def test_sum_all_can_win_on_its_own_evidence(self):
        # The candidate set is not rigged toward the two main
        # conventions: evidence that only sum-all fits selects it.
        ev = (((4, "*", 3, "-", 2), 9),)  # 4+3+2; prec/ltr give 10
        self.assertEqual(consistent_candidates(ev), ["sum-all"])
        self.assertEqual(solve_expression42((1, "*", 5, "+", 2), ev), 8)


class Cycle42OracleTests(unittest.TestCase):
    """Independent pins (bug-hunt B, finding 1): the generator
    and the solver carry twin candidate implementations, so
    suite-internal comparisons alone are circular. These tests
    pin the conventions against Python's own expression
    evaluation and hand-computed cases."""

    def test_precedence_matches_python_eval(self):
        import itertools
        for a, b, c in [(10, 2, 3), (5, 2, 3), (7, 4, 2), (3, 9, 5)]:
            for op1, op2 in itertools.product("+-*", "+-*"):
                expr = (a, op1, b, op2, c)
                want = eval(f"{a}{op1}{b}{op2}{c}")  # noqa: S307 - ints only
                ev = (((expr, want)),)
                self.assertEqual(solve_expression42(expr, ev), want, expr)

    def test_hand_computed_cases(self):
        # 10 - 2 * 3: precedence 4, left-to-right 24.
        self.assertEqual(
            solve_expression42((10, "-", 2, "*", 3),
                               (((10, "-", 2, "*", 3), 4),)), 4)
        self.assertEqual(
            solve_expression42((10, "-", 2, "*", 3),
                               (((10, "-", 2, "*", 3), 24),)), 24)
        # 8 + 4 * 2: precedence 16, left-to-right 24, sum-all 14.
        self.assertEqual(
            solve_expression42((8, "+", 4, "*", 2),
                               (((8, "+", 4, "*", 2), 14),)), 14)


class Cycle42HuntRegressionTests(unittest.TestCase):
    """Regressions for the Cycle 42 bug hunt (reports
    internal/HUNT-42-A.md and internal/HUNT-42-B.md)."""

    def test_raising_evidence_iterator_abstains(self):
        def boom():
            yield ((4, "+", 3, "*", 2), 10)
            raise ValueError("boom")
        self.assertIsNone(solve_expression42(DISC, boom()))

    def test_dict_evidence_rejected(self):
        self.assertIsNone(consistent_candidates({(4, "+", 3, "*", 2): 10}))
        self.assertIsNone(solve_expression42(
            DISC, {((4, "+", 3, "*", 2), 10): 999}))

    def test_lying_equality_subclasses_rejected(self):
        class LieInt(int):
            def __eq__(self, other):
                return True
            def __hash__(self):
                return 0
        self.assertIsNone(solve_expression42(DISC, (((4, "+", 3, "*", 2),
                                                     LieInt(999)),)))
        self.assertIsNone(solve_expression42((LieInt(5), "+", 2, "*", 3),
                                             PREC_EVIDENCE))

    def test_bounds(self):
        big = (10 ** 13, "*", 2, "*", 3)
        self.assertIsNone(solve_expression42(big, PREC_EVIDENCE))
        many = tuple(((i % 7 + 2, "+", 3, "*", 2), 10) for i in range(5000))
        self.assertIsNone(consistent_candidates(many))

    def test_pooling_claim_catches_repeated_seeds(self):
        result = run_research42(seeds=("dup", "dup"), per_family=20)
        self.assertFalse(result["claims"]["pooling-complete"])
        self.assertFalse(result["all_claims_hold"])


class Cycle42MeasurementTests(unittest.TestCase):

    def test_all_claims_hold(self):
        result = run_research42()
        self.assertEqual(result["duplicates_dropped"], 0)
        for name, ok in result["claims"].items():
            self.assertTrue(ok, f"{name}: {result['families']}")
        self.assertTrue(result["all_claims_hold"])
        self.assertEqual(result["no_evidence_baseline"]["answered"], 0)


if __name__ == "__main__":
    unittest.main()
