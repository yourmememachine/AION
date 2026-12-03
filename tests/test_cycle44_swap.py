import hashlib
import pathlib
import unittest

from memory.heldout44 import generate_heldout44
from memory.research42 import solve_expression42
from memory.research43 import solve_string43
from memory.research44 import measure44

ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestGeneratorIntegrity(unittest.TestCase):
    def test_hash_pinned_in_build_record(self):
        digest = hashlib.sha256(
            (ROOT / "memory" / "heldout44.py").read_bytes()).hexdigest()
        record = (ROOT / "internal" / "BUILD-CYCLE-44.md").read_text()
        self.assertIn(digest, record)

    def test_harness_hash_pinned_in_build_record(self):
        digest = hashlib.sha256(
            (ROOT / "memory" / "research44.py").read_bytes()).hexdigest()
        record = (ROOT / "internal" / "BUILD-CYCLE-44.md").read_text()
        self.assertIn(digest, record)

    def test_families_present_and_full(self):
        data = generate_heldout44(1, per_family=5)
        self.assertEqual(set(data), {"arith-swap", "string-swap"})
        for items in data.values():
            self.assertEqual(len(items), 5)

    def test_pairs_actually_separate(self):
        data = generate_heldout44(3, per_family=10)
        for items in data.values():
            for item in items:
                self.assertNotEqual(item["expected_a"],
                                    item["expected_b"])
                # Same sources, rival labels: the two evidence
                # sets share sources and differ in labels.
                src_a = [s for s, _ in item["evidence_a"]]
                src_b = [s for s, _ in item["evidence_b"]]
                self.assertEqual(src_a, src_b)
                self.assertNotEqual(list(item["evidence_a"]),
                                    list(item["evidence_b"]))
                self.assertNotIn(item["query"], src_a)


class TestSwapUnits(unittest.TestCase):
    def test_arith_hand_pair_flips(self):
        # Query 2+3*4: precedence 14, left-to-right 20.
        # Evidence sources are DIFFERENT expressions from the
        # query (hunt F-B1: an earlier version labelled the
        # query itself, which a lookup solver could pass).
        # Source 4+5*2: precedence 14, left-to-right 18.
        # Source 5*2+1: 11 under both (non-discriminating).
        ev_prec = [((4, "+", 5, "*", 2), 14),
                   ((5, "*", 2, "+", 1), 11)]
        ev_ltr = [((4, "+", 5, "*", 2), 18),
                  ((5, "*", 2, "+", 1), 11)]
        self.assertEqual(
            solve_expression42((2, "+", 3, "*", 4), ev_prec), 14)
        self.assertEqual(
            solve_expression42((2, "+", 3, "*", 4), ev_ltr), 20)

    def test_string_hand_pair_flips(self):
        ev_rc = [("ab cd", "dc ba"), ("ef gh", "hg fe")]
        ev_rw = [("ab cd", "cd ab"), ("ef gh", "gh ef")]
        self.assertEqual(solve_string43(ev_rc, "ij kl"), "lk ji")
        self.assertEqual(solve_string43(ev_rw, "ij kl"), "kl ij")

    def test_mixed_labels_abstain(self):
        mixed = [("ab cd", "dc ba"), ("ab cd", "cd ab")]
        self.assertIsNone(solve_string43(mixed, "ij kl"))
        mixed_a = [((2, "+", 3, "*", 4), 14),
                   ((2, "+", 3, "*", 4), 20)]
        self.assertIsNone(
            solve_expression42((4, "+", 5, "*", 2), mixed_a))

    def test_order_reversal_same_answer(self):
        ev = [("ab cd", "dc ba"), ("ef gh", "hg fe")]
        self.assertEqual(solve_string43(ev, "ij kl"),
                         solve_string43(ev[::-1], "ij kl"))


class TestIndependentOracle(unittest.TestCase):
    def test_oracle_rederives_paired_expectations(self):
        def prec(expr):
            a, o1, b, o2, c = expr
            def ap(x, op, y):
                return x + y if op == "+" else (
                    x - y if op == "-" else x * y)
            if o2 == "*" and o1 in "+-":
                return ap(a, o1, ap(b, o2, c))
            return ap(ap(a, o1, b), o2, c)

        def ltr(expr):
            a, o1, b, o2, c = expr
            def ap(x, op, y):
                return x + y if op == "+" else (
                    x - y if op == "-" else x * y)
            return ap(ap(a, o1, b), o2, c)

        arith = {"precedence": prec, "left-to-right": ltr}
        data = generate_heldout44(7, per_family=10)
        for item in data["arith-swap"]:
            self.assertEqual(item["expected_a"],
                             arith[item["target_a"]](item["query"]))
            self.assertEqual(item["expected_b"],
                             arith[item["target_b"]](item["query"]))
        def str_oracle(target, s):
            if target == "reverse-chars":
                return s[::-1]
            if target == "reverse-words":
                return " ".join(src for src in s.split(" ")[::-1])
            return s.upper()

        for item in data["string-swap"]:
            for target, ev, exp in (
                    (item["target_a"], item["evidence_a"],
                     item["expected_a"]),
                    (item["target_b"], item["evidence_b"],
                     item["expected_b"])):
                for src, dst in ev:
                    self.assertEqual(dst, str_oracle(target, src))
                # Re-derive the expectation from the QUERY too
                # (hunt F-B2: labels alone are half an oracle).
                self.assertEqual(exp, str_oracle(target,
                                                 item["query"]))


class TestMeasurement(unittest.TestCase):
    def test_all_claims_hold(self):
        result = measure44()
        self.assertTrue(result["all_claims_hold"], result)
        self.assertEqual(result["duplicates_dropped"], 0)
        for row in result["families"].values():
            self.assertEqual(row["flips"], row["total"])
            self.assertEqual(row["total"], 60)

    def test_empty_seeds_report_no_claims(self):
        result = measure44(seeds=())
        self.assertFalse(result["all_claims_hold"])

    def test_repeated_seed_breaks_pooling_claim(self):
        result = measure44(seeds=(4401, 4401))
        self.assertFalse(result["claims"]["pooling_complete"])

    def test_malformed_measure_arguments_rejected(self):
        # Hunt F-B3: the harness validates its inputs instead
        # of silently iterating a string as seeds or
        # truncating a float per_family.
        with self.assertRaises(TypeError):
            measure44(seeds="abc")
        with self.assertRaises(ValueError):
            measure44(per_family=2.5)
        with self.assertRaises(ValueError):
            measure44(per_family="5")

    def test_solver_hashes_pinned_in_build_record(self):
        # Hunt F-B4: the solvers under measurement are claimed
        # "used unchanged" -- pin their hashes here too.
        record = (ROOT / "internal" / "BUILD-CYCLE-44.md").read_text()
        for name in ("research42.py", "research43.py"):
            digest = hashlib.sha256(
                (ROOT / "memory" / name).read_bytes()).hexdigest()
            self.assertIn(digest, record)


if __name__ == "__main__":
    unittest.main()
