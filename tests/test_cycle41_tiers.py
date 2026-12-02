"""Cycle 41 confidence tiers: generator integrity, unit, measurement, regression."""

import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout40 import generate_heldout40
from memory.heldout41 import generate_heldout41
from memory.research40 import predict_next_v2
from memory.research41 import (TIER_HIGH, TIER_LOW, TIER_MEDIUM,
                               predict_next_tiered, run_research41)
from memory.transfer import TransferError

FAMILIES = {"trap-cubic6", "short-cubic", "long-cubic"}


def _diffs(seq):
    return [y - x for x, y in zip(seq, seq[1:])]


def _cubic_next(seq):
    diffs = _diffs(seq)
    second = _diffs(diffs)
    third = _diffs(second)
    return seq[-1] + diffs[-1] + second[-1] + third[-1]


class Cycle41GeneratorTests(unittest.TestCase):

    def test_heldout41_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/heldout41.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-41.md").read_text()
        self.assertIn(digest, record)

    def test_deterministic_complete_disjoint(self):
        a = generate_heldout41("seed-a", 6)
        self.assertEqual(a, generate_heldout41("seed-a", 6))
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        seqs = [tuple(it["sequence"]) for it in a]
        self.assertEqual(len(set(seqs)), len(seqs))

    def test_rejects_small_counts(self):
        with self.assertRaises(TransferError):
            generate_heldout41("seed-a", 3)

    def test_trap_structure(self):
        # The trap: shown terms are exactly cubic, the true 7th
        # term is NOT the cubic continuation.
        for item in generate_heldout41("seed-b", 10):
            if item["family"] != "trap-cubic6":
                continue
            seq = item["sequence"]
            self.assertEqual(len(seq), 6)
            third = _diffs(_diffs(_diffs(seq)))
            self.assertEqual(len(set(third)), 1)
            self.assertNotEqual(third[0], 0)
            self.assertNotEqual(item["expected"], _cubic_next(seq))

    def test_short_and_long_structure(self):
        for item in generate_heldout41("seed-b", 10):
            seq = item["sequence"]
            if item["family"] == "short-cubic":
                self.assertIn(len(seq), (6, 7, 8))
                self.assertEqual(item["expected"], _cubic_next(seq))
            elif item["family"] == "long-cubic":
                self.assertTrue(9 <= len(seq) <= 12)
                self.assertEqual(item["expected"], _cubic_next(seq))


class Cycle41TierUnitTests(unittest.TestCase):

    def test_cubic_tier_by_length(self):
        cubic = [3 + 2 * i - i * i + 2 * i ** 3 for i in range(12)]
        self.assertEqual(predict_next_tiered(cubic[:6])[1], TIER_LOW)
        self.assertEqual(predict_next_tiered(cubic[:7])[1], TIER_MEDIUM)
        self.assertEqual(predict_next_tiered(cubic[:8])[1], TIER_MEDIUM)
        self.assertEqual(predict_next_tiered(cubic[:9])[1], TIER_HIGH)
        self.assertEqual(predict_next_tiered(cubic)[1], TIER_HIGH)

    def test_value_matches_v2(self):
        samples = [
            [5, 9, 13, 17, 21],
            [2, 6, 18, 54, 162],
            [1, 4, 9, 16, 25, 36],
            [7, 7, 7, 7],
            [3 + 2 * i - i * i + 2 * i ** 3 for i in range(10)],
        ]
        for seq in samples:
            out = predict_next_tiered(seq)
            self.assertIsNotNone(out, seq)
            self.assertEqual(out[0], predict_next_v2(seq))

    def test_abstention_and_containers(self):
        self.assertIsNone(predict_next_tiered([1, 2, 4, 7, 11, 17, 25]))
        self.assertIsNone(predict_next_tiered({1, 2, 3, 4, 5, 6}))
        self.assertIsNone(predict_next_tiered("123456"))
        self.assertIsNone(predict_next_tiered(None))

    def test_nested_regimes_agreeing_not_penalised(self):
        # Bug-hunt F2 fix: constant and additive sequences are
        # nested inside wider regimes that AGREE on the next
        # value; agreement is not contest, so long instances
        # tier by the most conservative agreeing regime.
        self.assertEqual(predict_next_tiered([7] * 12), (7, TIER_HIGH))
        arith = [5 + 4 * i for i in range(12)]
        self.assertEqual(predict_next_tiered(arith), (53, TIER_HIGH))

    def test_trap_generalises_disclosed_limit(self):
        # Disclosed limit (review F1): the vanishing-product
        # construction defeats the tier at longer lengths too.
        # The tier counts within-regime evidence; it is not
        # trap resistance. This test pins the limit honestly.
        base = [7 + 2 * i + 3 * i * i + i ** 3 for i in range(9)]
        import math
        true_next = (7 + 2 * 9 + 3 * 81 + 729) + math.factorial(9)
        out = predict_next_tiered(base)
        self.assertEqual(out[1], TIER_HIGH)
        self.assertNotEqual(out[0], true_next)

    def test_iterator_input(self):
        cubic = [3 + 2 * i - i * i + 2 * i ** 3 for i in range(10)]
        self.assertEqual(predict_next_tiered(iter(cubic)),
                         predict_next_tiered(cubic))


class Cycle41MeasurementTests(unittest.TestCase):

    def test_all_claims_hold(self):
        result = run_research41()
        self.assertEqual(result["duplicates_dropped"], 0)
        for name, ok in result["claims"].items():
            self.assertTrue(ok, f"{name}: {result['families']}")
        self.assertTrue(result["all_claims_hold"])

    def test_trap_v2_contrast(self):
        # Disclosure check: bare v2 DOES fall for the trap --
        # it predicts on every trap item and is always wrong.
        result = run_research41()
        trap = result["families"]["trap-cubic6"]
        self.assertEqual(trap["v2"]["predicted"], trap["v2"]["n"])
        self.assertEqual(trap["v2"]["correct"], 0)
        self.assertEqual(trap["tiered"]["confident"], 0)


class Cycle41RegressionTests(unittest.TestCase):

    def test_values_match_v2_on_cycle40_families(self):
        for seed in ("c41-reg-1", "c41-reg-2", "c41-reg-3"):
            for item in generate_heldout40(seed, 20):
                out = predict_next_tiered(item["sequence"])
                bare = predict_next_v2(item["sequence"])
                if bare is None:
                    self.assertIsNone(out)
                else:
                    self.assertIsNotNone(out)
                    self.assertEqual(out[0], bare)

    def test_new_cubic_fully_confident(self):
        for item in generate_heldout40("c41-reg-1", 20):
            if item["family"] != "new-cubic":
                continue
            out = predict_next_tiered(item["sequence"])
            self.assertIsNotNone(out)
            self.assertEqual(out[1], TIER_HIGH)
            self.assertEqual(out[0], item["expected"])


if __name__ == "__main__":
    unittest.main()
