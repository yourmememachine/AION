"""Cycle 39 OOD transfer: generator integrity + measurement."""

import hashlib
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout39 import generate_ood39
from memory.research38 import predict_next
from memory.research39 import run_research39
from memory.transfer import TransferError

FAMILIES = {"ood-additive", "ood-multiplicative", "ood-quadratic",
            "ood-constant", "ood-cubic", "ood-near-miss"}


class Cycle39GeneratorTests(unittest.TestCase):

    def test_heldout39_hash_matches_build_record(self):
        root = Path(__file__).resolve().parents[1]
        digest = hashlib.sha256(
            (root / "memory/heldout39.py").read_bytes()).hexdigest()
        record = (root / "internal/BUILD-CYCLE-39.md").read_text()
        self.assertIn(digest, record)

    def test_deterministic_complete_disjoint(self):
        a = generate_ood39("seed-a", 6)
        self.assertEqual(a, generate_ood39("seed-a", 6))
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        seqs = [tuple(it["sequence"]) for it in a]
        self.assertEqual(len(set(seqs)), len(seqs))

    def test_rejects_small_counts(self):
        with self.assertRaises(TransferError):
            generate_ood39("seed-a", 3)

    def test_ranges_are_outside_cycle38(self):
        for item in generate_ood39("seed-b", 10):
            seq = item["sequence"]
            if item["family"] == "ood-additive":
                self.assertGreaterEqual(abs(seq[0]), 1_000_000)
                step = seq[1] - seq[0]
                self.assertGreaterEqual(abs(step), 5_000)
                self.assertGreaterEqual(len(seq), 9)
            elif item["family"] == "ood-quadratic":
                diffs = [y - x for x, y in zip(seq, seq[1:])]
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                self.assertEqual(len(set(second)), 1)
                self.assertGreaterEqual(abs(second[0]) // 2, 100)
                self.assertGreaterEqual(abs(seq[0]), 1_000_000)
            elif item["family"] == "ood-constant":
                self.assertGreaterEqual(abs(seq[0]), 1_000_000)
                self.assertGreaterEqual(len(seq), 9)
            elif item["family"] == "ood-multiplicative":
                ratios = {Fraction(y, x) for x, y in zip(seq, seq[1:])}
                self.assertEqual(len(ratios), 1)
                self.assertIn(abs(ratios.pop()), (4, 5))
            elif item["family"] == "ood-cubic":
                diffs = [y - x for x, y in zip(seq, seq[1:])]
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                third = [y - x for x, y in zip(second, second[1:])]
                self.assertEqual(len(set(third)), 1)
                self.assertNotEqual(third[0], 0)
                self.assertGreater(len(set(second)), 1)
                self.assertIsNone(item["expected"])
            elif item["family"] == "ood-near-miss":
                diffs = [y - x for x, y in zip(seq, seq[1:])]
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                self.assertGreater(len(set(diffs)), 1)
                self.assertGreater(len(set(second)), 1)
                if all(x != 0 for x in seq[:-1]):
                    ratios = {Fraction(y, x)
                              for x, y in zip(seq, seq[1:])}
                    self.assertGreater(len(ratios), 1)
                self.assertIsNone(item["expected"])

    def test_family_expected_values(self):
        for item in generate_ood39("seed-c", 8):
            seq, exp = item["sequence"], item["expected"]
            if item["family"] in ("ood-cubic", "ood-near-miss"):
                continue
            diffs = [y - x for x, y in zip(seq, seq[1:])]
            if item["family"] == "ood-additive":
                self.assertEqual(exp, seq[-1] + diffs[-1])
            elif item["family"] == "ood-multiplicative":
                ratios = {Fraction(y, x) for x, y in zip(seq, seq[1:])}
                self.assertEqual(len(ratios), 1)
                ratio = ratios.pop()
                self.assertEqual(ratio.denominator, 1)
                self.assertEqual(exp, seq[-1] * int(ratio))
            elif item["family"] == "ood-quadratic":
                second = [y - x for x, y in zip(diffs, diffs[1:])]
                self.assertEqual(len(set(second)), 1)
                self.assertEqual(exp, seq[-1] + diffs[-1] + second[-1])
            elif item["family"] == "ood-constant":
                self.assertEqual(exp, seq[-1])


class Cycle39MeasurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = run_research39()

    def test_structured_families_perfect(self):
        for fam in ("ood-additive", "ood-multiplicative",
                    "ood-quadratic", "ood-constant"):
            self.assertEqual(
                self.result["families"][fam]["researcher"]["accuracy"], 1.0)

    def test_abstain_families_zero_predictions(self):
        for fam in ("ood-cubic", "ood-near-miss"):
            self.assertEqual(
                self.result["families"][fam]["researcher"]["predicted"], 0)

    def test_constant_strict_beat_claim_fails_by_construction(self):
        # On constant sequences both baselines are also perfect,
        # so the pre-registered "strictly beats at least one
        # baseline" sub-claim cannot hold there. Asserted as a
        # tie so the failure stays on record (Cycle 38 lesson).
        entry = self.result["families"]["ood-constant"]
        self.assertEqual(entry["researcher"]["accuracy"],
                         entry["baseline_last"]["accuracy"])
        self.assertFalse(self.result["claims"]["ood-constant-beats-or-ties"])
        self.assertFalse(self.result["all_claims_hold"])

    def test_all_other_claims_hold(self):
        for name, ok in self.result["claims"].items():
            if name == "ood-constant-beats-or-ties":
                continue
            self.assertTrue(ok, name)

    def test_predictor_unmodified_from_cycle38(self):
        self.assertEqual(predict_next([2, 4, 6, 8]), 10)
        self.assertIsNone(predict_next([1, 2, 4, 9, 20]))


if __name__ == "__main__":
    unittest.main()
