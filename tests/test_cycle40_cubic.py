"""Cycle 40 cubic extension: generator integrity, unit, measurement, regression."""

import hashlib
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout39 import generate_ood39
from memory.heldout40 import generate_heldout40
from memory.research38 import predict_next
from memory.research39 import run_research39
from memory.research40 import predict_next_v2, run_research40
from memory.transfer import TransferError

FAMILIES = {"new-cubic", "abstain-quartic",
            "abstain-near-miss-cubic", "abstain-unstructured"}


def _diffs(seq):
    return [y - x for x, y in zip(seq, seq[1:])]


class Cycle40GeneratorTests(unittest.TestCase):

    def test_heldout40_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/heldout40.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-40.md").read_text()
        self.assertIn(digest, record)

    def test_deterministic_complete_disjoint(self):
        a = generate_heldout40("seed-a", 6)
        self.assertEqual(a, generate_heldout40("seed-a", 6))
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        seqs = [tuple(it["sequence"]) for it in a]
        self.assertEqual(len(set(seqs)), len(seqs))

    def test_rejects_small_counts(self):
        with self.assertRaises(TransferError):
            generate_heldout40("seed-a", 3)

    def test_family_structure(self):
        for item in generate_heldout40("seed-b", 10):
            seq = item["sequence"]
            diffs, second = _diffs(seq), _diffs(_diffs(seq))
            third = _diffs(second)
            if item["family"] == "new-cubic":
                self.assertEqual(len(set(third)), 1)
                self.assertGreaterEqual(abs(third[0]) // 6, 20)
                self.assertGreater(len(set(second)), 1)
                self.assertGreaterEqual(abs(seq[0]), 1_000_000)
                self.assertGreaterEqual(len(seq), 9)
                self.assertEqual(item["expected"],
                                 seq[-1] + diffs[-1] + second[-1] + third[-1])
            elif item["family"] == "abstain-quartic":
                fourth = _diffs(third)
                self.assertEqual(len(set(fourth)), 1)
                self.assertNotEqual(fourth[0], 0)
                self.assertGreater(len(set(third)), 1)
                self.assertIsNone(item["expected"])
            elif item["family"] == "abstain-near-miss-cubic":
                self.assertGreater(len(set(diffs)), 1)
                self.assertGreater(len(set(second)), 1)
                self.assertGreater(len(set(third)), 1)
                if all(x != 0 for x in seq[:-1]):
                    ratios = {Fraction(y, x)
                              for x, y in zip(seq, seq[1:])}
                    self.assertGreater(len(ratios), 1)
                self.assertIsNone(item["expected"])
            elif item["family"] == "abstain-unstructured":
                self.assertGreater(len(set(diffs)), 1)
                self.assertGreater(len(set(second)), 1)
                self.assertGreater(len(set(third)), 1)
                self.assertIsNone(item["expected"])


class Cycle40PredictorTests(unittest.TestCase):

    def test_cubic_unit(self):
        # 1, 8, 27, 64, 125, 216 -> cubes, next 343
        self.assertEqual(predict_next_v2([1, 8, 27, 64, 125, 216]), 343)
        self.assertIsNone(predict_next([1, 8, 27, 64, 125, 216]))

    def test_v1_regimes_unchanged(self):
        self.assertEqual(predict_next_v2([2, 4, 6, 8]), 10)
        self.assertEqual(predict_next_v2([3, 6, 12, 24]), 48)
        self.assertEqual(predict_next_v2([1, 4, 9, 16, 25]), 36)
        self.assertEqual(predict_next_v2([7, 7, 7, 7]), 7)

    def test_iterator_and_container_inputs(self):
        # Bug-hunt fix: an iterator must reach the cubic branch
        # (delegation used to consume it first).
        self.assertEqual(predict_next_v2(iter([1, 8, 27, 64, 125, 216])), 343)
        self.assertEqual(predict_next_v2((1, 8, 27, 64, 125, 216)), 343)
        # Unordered / byte-valued containers are not sequences here.
        self.assertIsNone(predict_next_v2({1, 8, 27, 64, 125, 216}))
        self.assertIsNone(predict_next_v2(bytes([1, 8, 27, 64, 125, 216])))
        self.assertIsNone(predict_next_v2(
            {1: None, 8: None, 27: None, 64: None, 125: None, 216: None}))

    def test_guards(self):
        self.assertIsNone(predict_next_v2([1, 8, 27, 64, 125]))  # < 6 terms
        self.assertIsNone(predict_next_v2([1.0, 8.0, 27.0, 64.0, 125.0, 216.0]))
        self.assertIsNone(predict_next_v2([True, 8, 27, 64, 125, 216]))
        self.assertIsNone(predict_next_v2(None))
        self.assertIsNone(predict_next_v2([1, 2, 4, 9, 20, 41]))  # no regime
        # quartic: i^4
        self.assertIsNone(predict_next_v2(
            [0, 1, 16, 81, 256, 625, 1296, 2401]))


class Cycle40MeasurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = run_research40()

    def test_new_cubic_perfect_and_beats_baselines(self):
        entry = self.result["families"]["new-cubic"]
        self.assertEqual(entry["v2"]["accuracy"], 1.0)
        self.assertEqual(entry["v1"]["predicted"], 0)
        self.assertGreater(entry["v2"]["accuracy"],
                           entry["baseline_last"]["accuracy"])
        self.assertGreater(entry["v2"]["accuracy"],
                           entry["baseline_additive"]["accuracy"])

    def test_abstain_families_zero_predictions(self):
        for fam in ("abstain-quartic", "abstain-near-miss-cubic",
                    "abstain-unstructured"):
            self.assertEqual(
                self.result["families"][fam]["v2"]["predicted"], 0, fam)

    def test_all_claims_hold(self):
        self.assertTrue(self.result["all_claims_hold"],
                        self.result["claims"])


class Cycle40RegressionTests(unittest.TestCase):
    """v2 must reproduce v1 on Cycle 39, except ood-cubic (the gain)."""

    def test_cycle39_agreement_except_cubic(self):
        items = []
        for seed in ("c40-reg", "c40-reg2", "c40-reg3"):
            items.extend(generate_ood39(seed, 10))
        for item in items:
            seq = item["sequence"]
            v1, v2 = predict_next(seq), predict_next_v2(seq)
            if item["family"] == "ood-cubic":
                diffs, second = _diffs(seq), _diffs(_diffs(seq))
                third = _diffs(second)
                self.assertIsNone(v1)
                self.assertEqual(
                    v2, seq[-1] + diffs[-1] + second[-1] + third[-1])
            else:
                self.assertEqual(v2, v1, item["family"])

    def test_cycle39_measurement_unchanged_for_v1(self):
        result = run_research39()
        for fam in ("ood-additive", "ood-multiplicative",
                    "ood-quadratic", "ood-constant"):
            self.assertEqual(
                result["families"][fam]["researcher"]["accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
