"""Cycle 37 fresh confirmation: generator integrity + measurement."""

import hashlib
import pathlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from memory.heldout37 import generate_fresh37
from memory.principles import (
    _program_eligible, induce_program, run_program,
)
from memory.transfer import TransferError
from memory.transfer37 import run_cycle37_measurement

FAMILIES = {
    "fresh-swap-ends", "fresh-swap-ends-words", "fresh-drop-first",
    "fresh-combo-dropfirst-sort", "fresh-correlated-first-min",
    "fresh-string-reverse-short",
}


class Cycle37GeneratorTests(unittest.TestCase):

    def test_heldout37_hash_matches_build_record(self):
        digest = hashlib.sha256(
            pathlib.Path("memory/heldout37.py").read_bytes()).hexdigest()
        record = pathlib.Path("internal/BUILD-CYCLE-37.md").read_text()
        self.assertIn(digest, record)

    def test_generators_deterministic_and_complete(self):
        a = generate_fresh37("seed-a", 6)
        b = generate_fresh37("seed-a", 6)
        self.assertEqual(a, b)
        self.assertEqual({it["family"] for it in a}, FAMILIES)
        self.assertEqual(len(a), 6 * len(FAMILIES))
        prompts = [it["prompt"] for it in a]
        self.assertEqual(len(set(prompts)), len(prompts))

    def test_generators_reject_small_counts(self):
        with self.assertRaises(TransferError):
            generate_fresh37("seed-a", 3)

    def test_swap_ends_family_construction(self):
        from memory.principles import parse_fewshot
        for item in generate_fresh37("seed-b", 6):
            if item["family"] not in (
                    "fresh-swap-ends", "fresh-swap-ends-words"):
                continue
            examples, query = parse_fewshot(item["prompt"])
            for xs, out in examples:
                self.assertEqual(out, [xs[-1]] + xs[1:-1] + [xs[0]])
                self.assertEqual(len(set(xs)), len(xs))
            self.assertEqual(
                item["expected"],
                str([query[-1]] + query[1:-1] + [query[0]]))

    def test_correlated_family_construction(self):
        from memory.principles import parse_fewshot
        for item in generate_fresh37("seed-b", 6):
            if item["family"] != "fresh-correlated-first-min":
                continue
            examples, query = parse_fewshot(item["prompt"])
            for xs, out in examples:
                self.assertEqual(xs[0], min(xs))
                self.assertEqual(min(xs), out)
            self.assertNotEqual(query[0], min(query))


class Cycle37PrimitiveTests(unittest.TestCase):

    def test_swap_ends_on_list_and_tuple(self):
        self.assertEqual(run_program(("swap_ends",), [1, 2, 3, 4]),
                         [4, 2, 3, 1])
        self.assertEqual(run_program(("swap_ends",), (1, 2, 3)),
                         (3, 2, 1))
        self.assertEqual(run_program(("swap_ends",), "abcd"), "dbca")

    def test_swap_ends_rejects_short_and_scalar(self):
        for bad in ([1], "a", 5):
            with self.assertRaises(Exception):
                run_program(("swap_ends",), bad)

    def test_swap_induced_from_lists_never_fires_on_string_query(self):
        # Bug-hunt regression (Cycle 37): episode-side gating
        # alone let a list-induced swap_ends fire on a string
        # query. The engine must abstain, never apply it.
        from memory.heldout35 import fewshot_prompt
        from memory.principles import (
            TransferMemoryEngine, _program_eligible_for_query,
        )
        self.assertFalse(
            _program_eligible_for_query(("swap_ends",), "abcd"))
        self.assertTrue(
            _program_eligible_for_query(("swap_ends",), [1, 2]))
        ex = [([1, 2, 3, 4], [4, 2, 3, 1]),
              ([5, 6, 7, 8], [8, 6, 7, 5]),
              ([9, 10, 11, 12], [12, 10, 11, 9])]
        prompt = fewshot_prompt(ex, "abcd")
        engine = TransferMemoryEngine(())
        self.assertEqual(engine.solve(prompt), "")

    def test_typed_eligibility_separates_strings(self):
        str_eps = [("ab", {}, "ba"), ("xy", {}, "yx"),
                   ("pq", {}, "qp")]
        list_eps = [([1, 2, 3], {}, [3, 2, 1]),
                    ([4, 5, 6], {}, [6, 5, 4]),
                    ([7, 8, 9], {}, [9, 8, 7])]
        self.assertFalse(_program_eligible(("swap_ends",), str_eps))
        self.assertTrue(_program_eligible(("swap_ends",), list_eps))
        # String induction finds reverse alone, never swap_ends.
        for program in induce_program(str_eps):
            self.assertNotIn("swap_ends", program)


class Cycle37MeasurementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.report = run_cycle37_measurement(per_family=10)

    def test_control_is_clean(self):
        self.assertTrue(self.report["control_clean"])

    def test_swap_ends_claims_on_fresh_set(self):
        for family in ("fresh-swap-ends", "fresh-swap-ends-words"):
            self.assertTrue(
                self.report["claims"][family],
                (family, self.report["families"][family]["end_to_end"]))

    def test_regression_families_stay_in_band(self):
        for family in ("fresh-drop-first",
                       "fresh-combo-dropfirst-sort",
                       "fresh-string-reverse-short"):
            self.assertTrue(
                self.report["claims"][family],
                (family, self.report["families"][family]["end_to_end"]))

    def test_correlated_family_no_false_applications(self):
        trap = self.report["families"][
            "fresh-correlated-first-min"]["trap"]
        self.assertEqual(trap["false_applications"], 0)


if __name__ == "__main__":
    unittest.main()
