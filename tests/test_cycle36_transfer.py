"""Cycle 36 OOD transfer suite: generator integrity + measurement."""

import hashlib
import pathlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout36 import generate_ood36
from memory.transfer import TransferError
from memory.transfer36 import run_cycle36_measurement

FAMILIES = {
    "ood-drop-first", "ood-swap-ends", "ood-shifted-min",
    "ood-combo-dropfirst-sort", "ood-combo-reverse-droplast",
    "ood-correlated-first-min",
}


class Cycle36GeneratorTests(unittest.TestCase):

    def test_heldout36_hash_matches_build_record(self):
        digest = hashlib.sha256(
            pathlib.Path("memory/heldout36.py").read_bytes()).hexdigest()
        record = pathlib.Path("internal/BUILD-CYCLE-36.md").read_text()
        self.assertIn(digest, record)

    def test_generators_deterministic_and_complete(self):
        a = generate_ood36("seed-a", 6)
        b = generate_ood36("seed-a", 6)
        self.assertEqual(a, b)
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        prompts = [it["prompt"] for it in a]
        self.assertEqual(len(set(prompts)), len(prompts))

    def test_generators_reject_small_counts(self):
        with self.assertRaises(TransferError):
            generate_ood36("seed-a", 3)

    def test_correlated_family_construction(self):
        # Every example must have first == min; every query first != min,
        # and the expected answer is the query's first element.
        from memory.principles import parse_fewshot
        for item in generate_ood36("seed-b", 6):
            if item["family"] != "ood-correlated-first-min":
                continue
            examples, query = parse_fewshot(item["prompt"])
            for xs, out in examples:
                self.assertEqual(xs[0], min(xs))
                self.assertEqual(min(xs), out)
            self.assertNotEqual(query[0], min(query))
            self.assertTrue(item["expected"] == f"{query[0]}" or
                            item["expected"] == str(query[0]))

    def test_combo_family_construction(self):
        from memory.principles import parse_fewshot
        for item in generate_ood36("seed-c", 6):
            examples, query = parse_fewshot(item["prompt"])
            if item["family"] == "ood-combo-dropfirst-sort":
                for xs, out in examples:
                    self.assertEqual(out, sorted(xs[1:]))
            if item["family"] == "ood-combo-reverse-droplast":
                for xs, out in examples:
                    self.assertEqual(out, list(reversed(xs))[:-1])


class Cycle36MeasurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.report = run_cycle36_measurement(per_family=10)

    def test_control_is_clean(self):
        self.assertTrue(self.report["control_clean"])

    def test_positive_families_transfer(self):
        for family in ("ood-drop-first", "ood-shifted-min"):
            self.assertTrue(
                self.report["claims"][family],
                (family, self.report["families"][family]["end_to_end"]))

    def test_swap_ends_gap_closed_by_cycle37(self):
        # Measured Cycle 36 gap, recorded in internal/BUILD-CYCLE-36.md:
        # swap-ends on LISTS was outside the engine's type scope (the
        # swap_ends primitive was string-only and absent from the
        # induction vocabulary); the failure mode was SAFE total
        # abstention. Cycle 37 closed that gap (primitive extended
        # to sequences, typed induction vocabulary) and confirmed it
        # on the FRESH Cycle 37 set — this family is dev data for
        # that fix, so its post-fix score is a consistency check,
        # not evidence (the runner's claim flag is mechanical —
        # end-to-end vs the floor — and now flips with the fix).
        entry = self.report["families"]["ood-swap-ends"]
        self.assertEqual(entry["end_to_end"], 1.0)
        self.assertEqual(entry["engine"]["selective_accuracy"], 1.0)
        self.assertTrue(self.report["claims"]["ood-swap-ends"])

    def test_correlated_family_no_false_applications(self):
        trap = self.report["families"]["ood-correlated-first-min"]["trap"]
        self.assertEqual(trap["false_applications"], 0)


if __name__ == "__main__":
    unittest.main()
