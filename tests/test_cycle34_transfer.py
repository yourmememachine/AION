"""Tests for the Cycle 34 out-of-distribution transfer suite."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.solver import classify
from memory.transfer import (
    TransferError,
    generate_ood,
    generate_shifted,
    run_transfer_measurement,
)

PUBLIC_SEED = "p2-public-7f3a91c2e4"
SEALED_SEED = "p2-sealed-bb2002"
SHIFTED_SEED = "c34-shifted-51cd90aa"
OOD_SEED = "c34-ood-9e77b1c4"
LESSON_FAMILIES = {"reverse", "largest", "sequence", "nth-word"}


def run_once():
    return run_transfer_measurement(
        public_seed=PUBLIC_SEED, sealed_seed=SEALED_SEED,
        shifted_seed=SHIFTED_SEED, ood_seed=OOD_SEED)


class TransferMeasurementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run_once()

    def test_overall_passed_with_honest_claim(self):
        r = self.report
        self.assertTrue(r["passed"])
        self.assertEqual(r["claim"], "within_family_transfer_only")
        self.assertTrue(r["shifted_transfer"])
        self.assertFalse(r["ood_transfer"])

    def test_in_distribution_gain_reproduced(self):
        tier = self.report["tiers"]["in_distribution"]
        self.assertGreater(tier["delta"], 0.20)

    def test_shifted_gain_clears_floor(self):
        tier = self.report["tiers"]["shifted"]
        self.assertGreaterEqual(tier["delta"], 0.20)
        self.assertGreater(tier["after"]["score"], tier["before"]["score"])

    def test_shifted_lesson_families_perfect_after(self):
        after = self.report["tiers"]["shifted"]["after"]["per_family"]
        for family in LESSON_FAMILIES:
            self.assertEqual(after[family], 1.0, family)

    def test_shifted_control_family_does_not_move(self):
        tier = self.report["tiers"]["shifted"]
        self.assertEqual(tier["after"]["per_family"]["arithmetic"],
                         tier["before"]["per_family"]["arithmetic"])

    def test_novel_ood_no_gain_and_no_harm(self):
        novel = self.report["novel_families"]
        self.assertEqual(novel["delta"], 0.0)
        self.assertEqual(novel["before"]["score"], 0.0)
        self.assertEqual(novel["after"]["score"], 0.0)

    def test_geometric_trap_not_solved_by_learned_rule(self):
        trap = self.report["geometric_trap"]
        self.assertEqual(trap["after"]["score"], 0.0)
        self.assertLessEqual(trap["delta"], 0.0)

    def test_controls_reproduce_baselines_on_every_tier(self):
        self.assertTrue(self.report["controls_ok"])
        for tier in self.report["tiers"].values():
            self.assertTrue(tier["control_matches_baseline"])

    def test_lessons_are_exactly_the_reuse_families(self):
        self.assertEqual(set(self.report["lesson_families"]),
                         LESSON_FAMILIES)
        audit = self.report["derivation_audit"]["families"]
        self.assertNotIn("modulo", audit)
        self.assertNotIn("geometric-sequence", audit)

    def test_report_contains_no_seeds(self):
        blob = repr(self.report)
        for seed in (PUBLIC_SEED, SEALED_SEED, SHIFTED_SEED, OOD_SEED):
            self.assertNotIn(seed, blob)


class GeneratorTests(unittest.TestCase):
    def test_novel_prompts_are_unclassifiable(self):
        for item in generate_ood(OOD_SEED):
            if item["family"] == "geometric-sequence":
                # The trap is deliberately classifiable — that is
                # what makes it a trap.
                self.assertEqual(classify(item["prompt"]), "sequence")
            else:
                self.assertIsNone(classify(item["prompt"]), item)

    def test_shifted_prompts_classify_to_their_family(self):
        for item in generate_shifted(SHIFTED_SEED):
            self.assertEqual(classify(item["prompt"]), item["family"],
                             item)

    def test_generators_deterministic_and_disjoint(self):
        self.assertEqual(generate_shifted(SHIFTED_SEED),
                         generate_shifted(SHIFTED_SEED))
        self.assertEqual(generate_ood(OOD_SEED), generate_ood(OOD_SEED))
        shifted = {i["prompt"] for i in generate_shifted(SHIFTED_SEED)}
        ood = {i["prompt"] for i in generate_ood(OOD_SEED)}
        self.assertFalse(shifted & ood)

    def test_small_per_family_rejected(self):
        with self.assertRaises(TransferError):
            generate_shifted(SHIFTED_SEED, 3)
        with self.assertRaises(TransferError):
            generate_ood(OOD_SEED, 3)

    def test_two_full_runs_identical(self):
        first, second = run_once(), run_once()
        for label in ("in_distribution", "shifted", "ood"):
            self.assertEqual(first["tiers"][label]["delta"],
                             second["tiers"][label]["delta"], label)
        self.assertEqual(first["claim"], second["claim"])


if __name__ == "__main__":
    unittest.main()
