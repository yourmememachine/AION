"""Cycle 46 tests -- depth-3 composition solving."""
import hashlib
import itertools
import os
import unittest

from memory.heldout46 import FUNCTION_CLASSES, generate_heldout46
from memory.research46 import CANDIDATES, measure46, solve_depth3_46


def _oracle_op(op, s):
    # Independent oracle, written from the operation names
    # only (reconciliation addendum, second hunt round):
    # R reverse-chars, W reverse-words, U upper-case.
    if op == "R":
        return s[::-1]
    if op == "W":
        return " ".join(reversed(s.split(" ")))
    return s.upper()


def _oracle_seq(seq, s):
    for op in seq:
        s = _oracle_op(op, s)
    return s


class TestFrozen46(unittest.TestCase):
    def test_classes_cover_27_sequences(self):
        seqs = [s for v in FUNCTION_CLASSES.values() for s in v]
        self.assertEqual(len(seqs), 27)
        self.assertEqual(len(set(seqs)), 27)
        self.assertTrue(all(len(s) == 3 for s in seqs))

    def test_generator_families(self):
        items = generate_heldout46("t46", 4)
        fams = {}
        for it in items:
            fams[it["family"]] = fams.get(it["family"], 0) + 1
        self.assertEqual(len(fams), 8)
        self.assertTrue(all(v == 4 for v in fams.values()))

    def test_generator_rejects_small_count(self):
        with self.assertRaises(Exception):
            generate_heldout46("t46", 3)

    def test_generator_hash_pinned(self):
        # The freeze rule (heldout46 header: a hash mismatch
        # voids the numbers) is enforced here, not just stated.
        path = os.path.join(os.path.dirname(__file__), "..",
                            "memory", "heldout46.py")
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(
            digest,
            "7b6f4d8a99899d3cf73d79be7706c3030f1c37ed6ac19ec7b02c2185d6f1d25a")

    def test_classes_match_independent_oracle(self):
        # FUNCTION_CLASSES grouping and the solver's
        # CANDIDATES are checked against a from-scratch
        # oracle partition of all 27 sequences -- previously
        # the grouping was only counted, never computed.
        probes = ["ab cde", "fgh ij", "kl mno", "pq rs",
                  "tuv wx", "yz ab"]
        partition = {}
        for seq in itertools.product("RWU", repeat=3):
            key = tuple(_oracle_seq(seq, p) for p in probes)
            partition.setdefault(key, set()).add("".join(seq))
        oracle_classes = {frozenset(v) for v in partition.values()}
        self.assertEqual(len(oracle_classes), 6)
        self.assertEqual(
            oracle_classes,
            {frozenset(v) for v in FUNCTION_CLASSES.values()})
        for name, seqs in FUNCTION_CLASSES.items():
            for p in probes:
                self.assertEqual(CANDIDATES[name](p),
                                 _oracle_seq(seqs[0], p))


class TestSolver46(unittest.TestCase):
    def test_candidates_are_six_distinct_functions(self):
        probe = "ab cde"
        outs = {fn(probe) for fn in CANDIDATES.values()}
        self.assertEqual(len(outs), 6)

    def test_discriminating_evidence_solves(self):
        # Expected values from the independent oracle, not
        # from CANDIDATES itself.
        ev = [("ab cde", _oracle_seq("RWU", "ab cde")),
              ("fgh ij", _oracle_seq("RWU", "fgh ij"))]
        self.assertEqual(solve_depth3_46(ev, "kl mno"),
                         _oracle_seq("RWU", "kl mno"))

    def test_no_evidence_abstains_on_generic_query(self):
        self.assertIsNone(solve_depth3_46([], "ab cde"))

    def test_weak_evidence_disagreeing_query_abstains(self):
        self.assertIsNone(solve_depth3_46([("aa aa", "AA AA")],
                                          "ab cde"))

    def test_weak_evidence_agreeing_query_answers(self):
        self.assertEqual(solve_depth3_46([("aa aa", "AA AA")],
                                         "aa aa"), "AA AA")

    def test_contradictory_evidence_abstains(self):
        ev = [("ab cde", "BA EDC"), ("ab cde", "AB CDE")]
        self.assertIsNone(solve_depth3_46(ev, "ab cde"))

    def test_non_ascii_abstains(self):
        # Hunt 46-A MEDIUM: outside ASCII, upper() expansion
        # breaks the class equivalence, so it must abstain.
        ev = [("ab cde", CANDIDATES["upper-rev-chars"]("ab cde"))]
        self.assertIsNone(solve_depth3_46(ev, "\ufb01x yz"))
        self.assertIsNone(solve_depth3_46(
            [("ab cde", "EDC BA")], "straße feld"))

    def test_malformed_never_raises(self):
        for bad_ev, bad_q in [
                (None, "ab cde"), ("nope", "ab cde"),
                ([("ab",)], "ab cde"), ([(1, 2)], "ab cde"),
                ([], ""), ([], None), ({"a": 1}, "ab cde")]:
            self.assertIsNone(solve_depth3_46(bad_ev, bad_q))

    def test_guard_caps_and_iterators(self):
        # Guards previously only spot-checked by hunters:
        # episode cap, length cap, non-ASCII evidence, and a
        # raising iterator all abstain.
        ev = [("ab cde", "EDC BA")] * 4097
        self.assertIsNone(solve_depth3_46(ev, "kl mno"))
        self.assertIsNone(solve_depth3_46(
            [("ab cde", "EDC BA")], "x" * 4097))
        self.assertIsNone(solve_depth3_46(
            [("straße feld", "DLef eßarts")], "ab cde"))

        def raising():
            yield ("ab cde", "EDC BA")
            raise RuntimeError("boom")

        self.assertIsNone(solve_depth3_46(raising(), "kl mno"))


class TestMeasure46(unittest.TestCase):
    def test_all_claims_hold(self):
        r = measure46()
        self.assertTrue(r["all_claims_hold"], r["claims"])
        self.assertEqual(r["duplicates_dropped"], 0)
        self.assertEqual(len(r["families"]), 8)

    def test_claims_recomputed_independently(self):
        # Recompute the headline claims from raw generated
        # items with the solver directly -- not via
        # measure46's own all_claims_hold verdict.
        items = generate_heldout46("recompute-46", 10)
        by_family = {}
        for it in items:
            ans = solve_depth3_46(list(it["evidence"]),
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
            self.assertIsNone(solve_depth3_46([], q))

    def test_measure_rejects_bad_args(self):
        with self.assertRaises(TypeError):
            measure46(seeds="c46-1")
        with self.assertRaises(ValueError):
            measure46(per_family=3)
        with self.assertRaises(TypeError):
            measure46(seeds=[123, None])
        with self.assertRaises(TypeError):
            measure46(seeds=[])


if __name__ == "__main__":
    unittest.main()
