"""Cycle 47 tests -- depth-3 solving over a wider operation set."""
import hashlib
import itertools
import os
import unittest

from memory.heldout47 import FUNCTION_CLASSES, generate_heldout47
from memory.research47 import CANDIDATES, measure47, solve_depth3_wide_47


def _oracle_op(op, s):
    # Independent oracle, written from the operation names
    # only: R reverse-chars, W reverse-words, U upper-case,
    # V reverse-each-word.
    if op == "R":
        return s[::-1]
    if op == "W":
        return " ".join(reversed(s.split(" ")))
    if op == "U":
        return s.upper()
    return " ".join(w[::-1] for w in s.split(" "))


def _oracle_seq(seq, s):
    for op in seq:
        s = _oracle_op(op, s)
    return s


class TestFrozen47(unittest.TestCase):
    def test_classes_cover_64_sequences(self):
        seqs = [s for v in FUNCTION_CLASSES.values() for s in v]
        self.assertEqual(len(seqs), 64)
        self.assertEqual(len(set(seqs)), 64)
        self.assertTrue(all(len(s) == 3 for s in seqs))

    def test_generator_families(self):
        items = generate_heldout47("t47", 4)
        fams = {}
        for it in items:
            fams[it["family"]] = fams.get(it["family"], 0) + 1
        self.assertEqual(len(fams), 10)
        self.assertTrue(all(v == 4 for v in fams.values()))

    def test_generator_rejects_small_count(self):
        with self.assertRaises(Exception):
            generate_heldout47("t47", 3)

    def test_generator_hash_pinned(self):
        # The freeze rule (heldout47 header: a hash mismatch
        # voids the numbers) is enforced here, not just stated.
        path = os.path.join(os.path.dirname(__file__), "..",
                            "memory", "heldout47.py")
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(
            digest,
            "93c62b8149b65356d39055eb7204518093f954c3c8b3bb374503577a7a828085")

    def test_classes_match_independent_oracle(self):
        # FUNCTION_CLASSES grouping and the solver's
        # CANDIDATES are checked against a from-scratch
        # oracle partition of all 64 sequences -- the
        # grouping is computed, never only counted.
        probes = ["ab cde", "fgh ij", "kl mno", "pq rs",
                  "tuv wx", "yz ab"]
        partition = {}
        for seq in itertools.product("RWUV", repeat=3):
            key = tuple(_oracle_seq(seq, p) for p in probes)
            partition.setdefault(key, set()).add("".join(seq))
        oracle_classes = {frozenset(v) for v in partition.values()}
        self.assertEqual(len(oracle_classes), 8)
        self.assertEqual(
            oracle_classes,
            {frozenset(v) for v in FUNCTION_CLASSES.values()})
        for name, seqs in FUNCTION_CLASSES.items():
            for p in probes:
                self.assertEqual(CANDIDATES[name](p),
                                 _oracle_seq(seqs[0], p))


class TestSolver47(unittest.TestCase):
    def test_candidates_are_eight_distinct_functions(self):
        probe = "ab cde"
        outs = {fn(probe) for fn in CANDIDATES.values()}
        self.assertEqual(len(outs), 8)

    def test_discriminating_evidence_solves(self):
        # Expected values from the independent oracle, not
        # from CANDIDATES itself.
        ev = [("ab cde", _oracle_seq("RWV", "ab cde")),
              ("fgh ij", _oracle_seq("RWV", "fgh ij"))]
        self.assertEqual(solve_depth3_wide_47(ev, "kl mno"),
                         _oracle_seq("RWV", "kl mno"))

    def test_identity_evidence_returns_query_unchanged(self):
        # The identity class is reachable at depth 3 in the
        # wider set: evidence for it must answer with the
        # query itself.
        ev = [("ab cde", "ab cde"), ("fgh ij", "fgh ij")]
        self.assertEqual(solve_depth3_wide_47(ev, "kl mno"), "kl mno")

    def test_no_evidence_abstains_on_generic_query(self):
        # Even though the identity is a candidate, with no
        # evidence the eight survivors disagree on a
        # generic query, so the solver abstains -- it never
        # defaults to identity.
        self.assertIsNone(solve_depth3_wide_47([], "ab cde"))

    def test_no_evidence_fixed_point_query_answers_by_agreement(self):
        # Hunt 47-A: on a query every candidate maps to the
        # same string (reversal- and upper-invariant), the
        # survivors-agree rule answers with no evidence.
        # The answer is forced under the closed world; the
        # baseline claim covers generic queries only.
        self.assertEqual(solve_depth3_wide_47([], "!!!"), "!!!")
        self.assertEqual(solve_depth3_wide_47([], "A A"), "A A")
        self.assertEqual(solve_depth3_wide_47([], "111"), "111")

    def test_classes_hold_on_wide_ascii_probes(self):
        # Hunt 47-A: the solver answers wider ASCII text
        # than the frozen measurement domain; the class
        # partition is pinned on wide shapes too (soundness
        # of the extension -- no measurement claim follows).
        probes = ["one two three four", "UPPER CASE", "a\tb c",
                  " trailing  spaces ", "x", "ab cd ef"]
        partition = {}
        for seq in itertools.product("RWUV", repeat=3):
            key = tuple(_oracle_seq(seq, p) for p in probes)
            partition.setdefault(key, set()).add("".join(seq))
        self.assertEqual(
            {frozenset(v) for v in partition.values()},
            {frozenset(v) for v in FUNCTION_CLASSES.values()})
        for name, seqs in FUNCTION_CLASSES.items():
            for p in probes:
                self.assertEqual(CANDIDATES[name](p),
                                 _oracle_seq(seqs[0], p))

    def test_weak_evidence_disagreeing_query_abstains(self):
        self.assertIsNone(solve_depth3_wide_47([("aa aa", "AA AA")],
                                               "ab cde"))
        self.assertIsNone(solve_depth3_wide_47([("aa aa", "aa aa")],
                                               "ab cde"))

    def test_weak_evidence_agreeing_query_answers(self):
        self.assertEqual(solve_depth3_wide_47([("aa aa", "AA AA")],
                                              "aa aa"), "AA AA")
        self.assertEqual(solve_depth3_wide_47([("aa aa", "aa aa")],
                                              "aa aa"), "aa aa")

    def test_contradictory_evidence_abstains(self):
        ev = [("ab cde", "BA EDC"), ("ab cde", "AB CDE")]
        self.assertIsNone(solve_depth3_wide_47(ev, "ab cde"))

    def test_non_ascii_abstains(self):
        ev = [("ab cde", CANDIDATES["upper-rev-chars"]("ab cde"))]
        self.assertIsNone(solve_depth3_wide_47(ev, "\ufb01x yz"))
        self.assertIsNone(solve_depth3_wide_47(
            [("ab cde", "EDC BA")], "straße feld"))

    def test_malformed_never_raises(self):
        for bad_ev, bad_q in [
                (None, "ab cde"), ("nope", "ab cde"),
                ([("ab",)], "ab cde"), ([(1, 2)], "ab cde"),
                ([], ""), ([], None), ({"a": 1}, "ab cde")]:
            self.assertIsNone(solve_depth3_wide_47(bad_ev, bad_q))

    def test_guard_caps_and_iterators(self):
        ev = [("ab cde", "EDC BA")] * 4097
        self.assertIsNone(solve_depth3_wide_47(ev, "kl mno"))
        self.assertIsNone(solve_depth3_wide_47(
            [("ab cde", "EDC BA")], "x" * 4097))
        self.assertIsNone(solve_depth3_wide_47(
            [("straße feld", "DLef eßarts")], "ab cde"))

        def raising():
            yield ("ab cde", "EDC BA")
            raise RuntimeError("boom")

        self.assertIsNone(solve_depth3_wide_47(raising(), "kl mno"))


class TestMeasure47(unittest.TestCase):
    def test_all_claims_hold(self):
        r = measure47()
        self.assertTrue(r["all_claims_hold"], r["claims"])
        self.assertEqual(r["duplicates_dropped"], 0)
        self.assertEqual(len(r["families"]), 10)

    def test_claims_recomputed_independently(self):
        # Recompute the headline claims from raw generated
        # items with the solver directly -- not via
        # measure47's own all_claims_hold verdict.
        items = generate_heldout47("recompute-47", 10)
        by_family = {}
        for it in items:
            ans = solve_depth3_wide_47(list(it["evidence"]),
                                       it["query"])
            by_family.setdefault(it["family"], []).append(
                (ans, it["expected"]))
        for fam, rows in by_family.items():
            if fam.startswith("disc-"):
                self.assertTrue(all(a is not None for a, _ in rows), fam)
                self.assertTrue(all(a == e for a, e in rows), fam)
            elif fam == "nondisc-disagree":
                self.assertTrue(all(a is None for a, _ in rows), fam)
            elif fam == "nondisc-agree":
                self.assertTrue(all(a == e for a, e in rows), fam)
        disc_queries = [it["query"] for it in items
                        if it["family"].startswith("disc-")]
        self.assertTrue(disc_queries)
        for q in disc_queries:
            self.assertIsNone(solve_depth3_wide_47([], q))

    def test_measure_rejects_bad_args(self):
        with self.assertRaises(TypeError):
            measure47(seeds="c47-1")
        with self.assertRaises(ValueError):
            measure47(per_family=3)
        with self.assertRaises(TypeError):
            measure47(seeds=[123, None])
        with self.assertRaises(TypeError):
            measure47(seeds=[])
        with self.assertRaises(TypeError):
            measure47(seeds=("dup-47", "dup-47"))

    def test_measure_tolerates_cross_seed_agree_collisions(self):
        # Hunt 47-B regression: these seed sets regenerate
        # one nondisc-agree item across seeds (tiny key
        # space: query == evidence source). Pooling must
        # account for the duplicate instead of failing the
        # whole measurement.
        r = measure47(seeds=("trial13-a", "trial13-b", "trial13-c"))
        self.assertGreaterEqual(r["duplicates_dropped"], 1)
        self.assertEqual(
            r["duplicates_by_family"].get("nondisc-agree"),
            r["duplicates_dropped"])
        self.assertTrue(r["all_claims_hold"], r["claims"])


if __name__ == "__main__":
    unittest.main()
