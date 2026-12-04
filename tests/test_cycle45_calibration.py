import hashlib
import math
import pathlib
import unittest

from memory.heldout45 import generate_heldout45
from memory.research41 import predict_next_tiered
from memory.research45 import measure45

ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestGeneratorIntegrity(unittest.TestCase):
    def test_hashes_pinned_in_build_record(self):
        record = (ROOT / "internal" / "BUILD-CYCLE-45.md").read_text()
        for name in ("heldout45.py", "research45.py", "research41.py"):
            digest = hashlib.sha256(
                (ROOT / "memory" / name).read_bytes()).hexdigest()
            self.assertIn(digest, record)

    def test_families_present_and_full(self):
        items = generate_heldout45("seed-x", count_per_family=5)
        fams = {}
        for it in items:
            fams.setdefault(it["family"], []).append(it)
        self.assertEqual(set(fams), {"genuine-cubic", "trap-cubic-long",
                                      "trap-quad-long"})
        for rows in fams.values():
            self.assertEqual(len(rows), 5)

    def test_trap_prefix_is_exactly_in_regime(self):
        # Independent re-derivation: the shown prefix of a trap
        # item must be exactly cubic (resp. quadratic), and the
        # expected value must differ from the in-regime
        # continuation by a non-zero multiple of n!.
        items = generate_heldout45("seed-y", count_per_family=10)
        for it in items:
            seq, n = it["sequence"], len(it["sequence"])
            if it["family"] == "genuine-cubic":
                continue
            degree = 3 if it["family"] == "trap-cubic-long" else 2
            diffs = list(seq)
            for _ in range(degree):
                diffs = [b - a for a, b in zip(diffs, diffs[1:])]
            self.assertEqual(len(set(diffs)), 1)
            self.assertNotEqual(diffs[0], 0)
            # In-regime continuation from finite differences.
            layers = [list(seq)]
            while len(layers[-1]) > 1:
                prev = layers[-1]
                layers.append([b - a for a, b in zip(prev, prev[1:])])
            nxt = 0
            for layer in reversed(layers):
                nxt = layer[-1] + nxt
            gap = it["expected"] - nxt
            self.assertNotEqual(gap, 0)
            self.assertEqual(gap % math.factorial(n), 0)

    def test_genuine_expected_is_continuation(self):
        items = generate_heldout45("seed-z", count_per_family=10)
        for it in items:
            if it["family"] != "genuine-cubic":
                continue
            out = predict_next_tiered(it["sequence"])
            self.assertIsNotNone(out)
            self.assertEqual(out[0], it["expected"])


class TestCalibrationUnits(unittest.TestCase):
    def test_long_cubic_trap_tiers_high_and_wrong(self):
        # Hand item: cubic i^3 shown for 9 terms; true next is
        # the cubic value plus 2 * 9!.
        seq = [i ** 3 for i in range(9)]
        out = predict_next_tiered(seq)
        self.assertEqual(out[1], "high")
        self.assertNotEqual(out[0], 9 ** 3 + 2 * math.factorial(9))

    def test_genuine_tiers_by_length(self):
        seq6 = [i ** 3 + 2 * i for i in range(6)]
        seq8 = [i ** 3 + 2 * i for i in range(8)]
        seq10 = [i ** 3 + 2 * i for i in range(10)]
        self.assertEqual(predict_next_tiered(seq6)[1], "low")
        self.assertEqual(predict_next_tiered(seq8)[1], "medium")
        self.assertEqual(predict_next_tiered(seq10)[1], "high")
        for seq in (seq6, seq8, seq10):
            n = len(seq)
            self.assertEqual(predict_next_tiered(seq)[0],
                             n ** 3 + 2 * n)


class TestMeasurement(unittest.TestCase):
    def test_all_claims_hold(self):
        result = measure45()
        self.assertTrue(result["all_claims_hold"], result)
        self.assertEqual(result["duplicates_dropped"], 0)
        for fam in ("trap-cubic-long", "trap-quad-long"):
            row = result["families"][fam]
            self.assertEqual(row["tiers"]["high"]["n"], 60)
            self.assertEqual(row["false_confidence_rate"], 1.0)
        genuine = result["per_tier_genuine"]
        for tier in ("high", "medium", "low"):
            self.assertEqual(genuine[tier]["accuracy"], 1.0)
            self.assertGreater(genuine[tier]["n"], 0)

    def test_empty_seeds_report_no_claims(self):
        result = measure45(seeds=())
        self.assertFalse(result["all_claims_hold"])

    def test_repeated_seed_breaks_pooling_claim(self):
        result = measure45(seeds=("c45-1", "c45-1"))
        self.assertFalse(result["claims"]["pooling_complete"])

    def test_malformed_measure_arguments_rejected(self):
        with self.assertRaises(TypeError):
            measure45(seeds="abc")
        with self.assertRaises(ValueError):
            measure45(per_family=2.5)
        with self.assertRaises(ValueError):
            measure45(per_family="5")
        # Hunt 45 F1: below the generator's minimum, the
        # harness itself raises ValueError.
        with self.assertRaises(ValueError):
            measure45(per_family=3)

    def test_empty_tiers_report_no_accuracy(self):
        # Hunt 45-B F2: an empty tier has accuracy None, not
        # a measured-looking 0.0; the trap-side bucket exists.
        result = measure45()
        self.assertIsNone(result["per_tier_trap"]["medium"]["accuracy"])
        self.assertEqual(result["per_tier_trap"]["high"]["accuracy"], 0.0)
        self.assertEqual(result["per_tier_trap"]["high"]["n"], 120)
        self.assertTrue(result["claims"]["genuine_fully_predicted"])


if __name__ == "__main__":
    unittest.main()
