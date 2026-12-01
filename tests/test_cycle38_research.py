"""Cycle 38 research experiment: generator integrity + measurement."""

import hashlib
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout38 import generate_fresh38
from memory.research38 import predict_next, run_research38
from memory.transfer import TransferError

FAMILIES = {
    "research-additive", "research-multiplicative",
    "research-quadratic", "research-constant",
    "research-unstructured",
}


class Cycle38GeneratorTests(unittest.TestCase):

    def test_heldout38_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/heldout38.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-38.md").read_text()
        self.assertIn(digest, record)

    def test_generators_deterministic_and_complete(self):
        a = generate_fresh38("seed-a", 6)
        b = generate_fresh38("seed-a", 6)
        self.assertEqual(a, b)
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        seqs = [tuple(it["sequence"]) for it in a]
        self.assertEqual(len(set(seqs)), len(seqs))

    def test_generators_reject_small_counts(self):
        with self.assertRaises(TransferError):
            generate_fresh38("seed-a", 3)

    def test_family_construction(self):
        for item in generate_fresh38("seed-b", 8):
            seq, exp = item["sequence"], item["expected"]
            diffs = [y - x for x, y in zip(seq, seq[1:])]
            if item["family"] == "research-additive":
                self.assertEqual(len(set(diffs)), 1)
                self.assertEqual(exp, seq[-1] + diffs[-1])
            elif item["family"] == "research-multiplicative":
                ratios = {y // x for x, y in zip(seq, seq[1:])}
                self.assertEqual(len(ratios), 1)
                self.assertEqual(exp, seq[-1] * ratios.pop())
            elif item["family"] == "research-quadratic":
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                self.assertEqual(len(set(second)), 1)
                self.assertNotEqual(len(set(diffs)), 1)
                if all(x != 0 for x in seq[:-1]):
                    ratios = {Fraction(y, x)
                              for x, y in zip(seq, seq[1:])}
                    self.assertNotEqual(len(ratios), 1)
                self.assertEqual(exp, seq[-1] + diffs[-1] + second[-1])
            elif item["family"] == "research-constant":
                self.assertEqual(len(set(seq)), 1)
                self.assertEqual(exp, seq[-1])
            elif item["family"] == "research-unstructured":
                self.assertIsNone(exp)
                self.assertNotEqual(len(set(diffs)), 1)
                if all(x != 0 for x in seq[:-1]):
                    ratios = {Fraction(y, x)
                              for x, y in zip(seq, seq[1:])}
                    self.assertNotEqual(len(ratios), 1)
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                self.assertNotEqual(len(set(second)), 1)


class Cycle38PredictorTests(unittest.TestCase):

    def test_each_regime(self):
        self.assertEqual(predict_next([3, 7, 11, 15, 19]), 23)
        self.assertEqual(predict_next([2, 6, 18, 54, 162]), 486)
        self.assertEqual(predict_next([1, 4, 9, 16, 25]), 36)
        self.assertEqual(predict_next([5, 5, 5, 5]), 5)

    def test_abstains_without_regime_or_data(self):
        self.assertIsNone(predict_next([4, 9, 2, 17, 8]))
        self.assertIsNone(predict_next([1, 2]))
        self.assertIsNone(predict_next([]))

    def test_negative_ratio(self):
        self.assertEqual(predict_next([3, -6, 12, -24, 48]), -96)

    def test_length3_never_quadratic(self):
        # Bug-hunt regression (Cycle 38): with 3 terms the
        # second difference is a single value, so "constant
        # second difference" is vacuous — random 3-term
        # sequences must abstain, not extrapolate.
        for seq in ([10, 0, 100], [5, 1, 99], [0, 7, 3],
                    [999, -999, 12345], [7, 7, 2]):
            self.assertIsNone(predict_next(seq), seq)

    def test_non_integer_input_abstains(self):
        # Bug-hunt regression (Cycle 38): the instrument is
        # integer-only; anything else abstains, never raises.
        for bad in (["a", "b", "c"], "abc", [None, None, None],
                    [1, "2", 3], [1.5, 3.0, 6.0, 12.0],
                    [True, True, True], 123, None):
            self.assertIsNone(predict_next(bad), bad)


class Cycle38MeasurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.report = run_research38(per_family=10)

    def test_claim_families_at_floor(self):
        for family in ("research-additive", "research-multiplicative",
                       "research-quadratic", "research-constant"):
            self.assertTrue(self.report["claims"][family], family)

    def test_unstructured_zero_confident_predictions(self):
        self.assertTrue(
            self.report["claims"]["research-unstructured"])
        entry = self.report["families"]["research-unstructured"]
        self.assertEqual(entry["researcher"]["predicted"], 0)
        self.assertEqual(entry["baseline_additive"]["predicted"],
                         entry["baseline_additive"]["n"])

    def test_beats_baselines_where_a_beat_is_possible(self):
        for family in ("research-multiplicative", "research-quadratic"):
            self.assertTrue(
                self.report["claims"][f"{family}-beats-baselines"],
                family)

    def test_additive_baseline_tie_recorded_not_hidden(self):
        # Pre-registered strict-beat claim FAILED on the additive
        # family: the always-additive baseline is the additive
        # hypothesis, so the researcher ties it 1.00 vs 1.00.
        # The failure stays in the record; it is not edited away.
        self.assertFalse(
            self.report["claims"]["research-additive-beats-baselines"])
        entry = self.report["families"]["research-additive"]
        self.assertEqual(entry["researcher"]["accuracy"],
                         entry["baseline_additive"]["accuracy"])
        self.assertGreater(entry["researcher"]["accuracy"],
                           entry["baseline_last"]["accuracy"])


if __name__ == "__main__":
    unittest.main()
