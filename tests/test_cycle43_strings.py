import hashlib
import pathlib
import unittest

from memory.heldout43 import generate_heldout43, CANDIDATES
from memory.research43 import solve_string43, measure43

ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestGeneratorIntegrity(unittest.TestCase):
    def test_hash_pinned_in_build_record(self):
        digest = hashlib.sha256(
            (ROOT / "memory" / "heldout43.py").read_bytes()).hexdigest()
        record = (ROOT / "internal" / "BUILD-CYCLE-43.md").read_text()
        self.assertIn(digest, record)

    def test_solver_hash_pinned_in_build_record(self):
        digest = hashlib.sha256(
            (ROOT / "memory" / "research43.py").read_bytes()).hexdigest()
        record = (ROOT / "internal" / "BUILD-CYCLE-43.md").read_text()
        self.assertIn(digest, record)

    def test_families_present_and_full(self):
        data = generate_heldout43(1, per_family=5)
        self.assertEqual(len(data), 5)
        for items in data.values():
            self.assertEqual(len(items), 5)

    def test_oracle_pins(self):
        # Hand-computed, independent of repo candidate code paths
        # beyond the plain definitions of the transforms.
        self.assertEqual("ab cd"[::-1], "dc ba")
        self.assertEqual(" ".join(reversed("ab cd".split(" "))), "cd ab")
        self.assertEqual("ab cd".upper(), "AB CD")


class TestSolverUnits(unittest.TestCase):
    def test_each_direction(self):
        self.assertEqual(
            solve_string43([("ab cd", "dc ba")], "ef gh"), "hg fe")
        self.assertEqual(
            solve_string43([("ab cd", "cd ab")], "ef gh"), "gh ef")
        self.assertEqual(
            solve_string43([("ab cd", "AB CD")], "ef gh"), "EF GH")

    def test_agreement_answers(self):
        self.assertEqual(solve_string43([("aa", "aa")], "aa aa"), "aa aa")

    def test_disagreement_abstains(self):
        self.assertIsNone(solve_string43([("aa", "aa")], "ab cd"))

    def test_no_evidence_abstains_on_discriminating_query(self):
        self.assertIsNone(solve_string43([], "ab cd"))

    def test_contradictory_evidence_abstains(self):
        self.assertIsNone(solve_string43([("ab cd", "zz zz")], "ef gh"))

    def test_malformed_inputs_abstain(self):
        for bad_query in (None, 7, "", "x" * 5000, b"ab"):
            self.assertIsNone(solve_string43([("ab", "ba")], bad_query))
        for bad_ev in ({"ab": "ba"}, {"ab"}, "ab", b"ab", None,
                       [("ab",)], [("ab", 3)], [(1, "ba")],
                       [("ab", "ba", "extra")]):
            self.assertIsNone(solve_string43(bad_ev, "cd"))

    def test_str_subclass_rejected(self):
        class S(str):
            pass
        self.assertIsNone(solve_string43([(S("ab"), S("ba"))], "cd"))
        self.assertIsNone(solve_string43([("ab", "ba")], S("cd")))

    def test_raising_iterator_abstains(self):
        def gen():
            yield ("ab", "ba")
            raise RuntimeError("boom")
        self.assertIsNone(solve_string43(gen(), "cd"))

    def test_oversized_evidence_abstains(self):
        ev = [("aa", "aa")] * 4097
        self.assertIsNone(solve_string43(ev, "aa"))

    def test_infinite_evidence_terminates_in_abstention(self):
        import itertools
        ev = itertools.repeat(("aa", "aa"))
        self.assertIsNone(solve_string43(ev, "aa"))

    def test_tuple_subclass_episode_rejected(self):
        class Evil(tuple):
            def __iter__(self):
                yield "ab cd"
                yield "dc ba"
        self.assertIsNone(solve_string43([Evil(("xx", "yy"))], "ef gh"))

    def test_surrogate_query_abstains(self):
        self.assertIsNone(
            solve_string43([("ab cd", "dc ba")], "ab \ud800"))

    def test_expanding_upper_output_abstains(self):
        self.assertIsNone(
            solve_string43([("ab cd", "AB CD")], "ß" * 4096))


class TestHuntRegressions(unittest.TestCase):
    def test_no_query_equals_evidence_source(self):
        for seed in (1, 2, 3, 4301, 4302, 4303):
            data = generate_heldout43(seed, per_family=20)
            for items in data.values():
                for item in items:
                    for src, _dst in item["evidence"]:
                        self.assertNotEqual(item["query"], src)

    def test_empty_seeds_report_no_claims(self):
        result = measure43(seeds=())
        self.assertFalse(result["all_claims_hold"])

    def test_independent_oracle_on_generated_items(self):
        # Expectations re-derived here with plain loops, not
        # via the repo candidate functions (hunt A-F4 / B).
        def rc(s):
            out = ""
            for ch in s:
                out = ch + out
            return out

        def rw(s):
            parts = s.split(" ")
            out = ""
            for i in range(len(parts) - 1, -1, -1):
                out += parts[i] + (" " if i else "")
            return out

        def up(s):
            return "".join(ch.upper() for ch in s)

        oracle = (rc, rw, up)
        data = generate_heldout43(7, per_family=10)
        for items in data.values():
            for item in items:
                survivors = [f for f in oracle
                             if all(f(a) == b
                                    for a, b in item["evidence"])]
                answers = {f(item["query"]) for f in survivors}
                got = solve_string43(item["evidence"], item["query"])
                if len(answers) == 1:
                    self.assertEqual(got, answers.pop())
                else:
                    self.assertIsNone(got)


class TestMeasurement(unittest.TestCase):
    def test_all_claims_hold(self):
        result = measure43()
        self.assertTrue(result["all_claims_hold"], result)
        self.assertEqual(result["duplicates_dropped"], 0)
        self.assertEqual(result["baseline_answered"], 0)

    def test_repeated_seed_breaks_pooling_claim(self):
        result = measure43(seeds=(4301, 4301))
        self.assertFalse(result["claims"]["pooling_complete"])


if __name__ == "__main__":
    unittest.main()
