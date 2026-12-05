"""Cycle 48 tests -- depth-4 solving over three operations."""
import hashlib
import itertools
import os
import unittest

from memory.heldout48 import FUNCTION_CLASSES, generate_heldout48
from memory.research48 import CANDIDATES, measure48, solve_depth4_48
from memory.transfer import TransferError


def _oracle_op(op, s):
    # Independent oracle, written from the operation names
    # only: R reverse-chars, W reverse-words, U upper-case.
    if op == "R":
        return s[::-1]
    if op == "W":
        return " ".join(reversed(s.split(" ")))
    return s.upper()


def _oracle_seq(seq, s):
    for op in seq:
        s = _oracle_op(op, s)
    return s


class TestFrozen48(unittest.TestCase):
    def test_classes_cover_81_sequences(self):
        seqs = [s for v in FUNCTION_CLASSES.values() for s in v]
        self.assertEqual(len(seqs), 81)
        self.assertEqual(len(set(seqs)), 81)
        self.assertTrue(all(len(s) == 4 for s in seqs))

    def test_generator_families(self):
        items = generate_heldout48("t48", 4)
        fams = {}
        for it in items:
            fams[it["family"]] = fams.get(it["family"], 0) + 1
        self.assertEqual(len(fams), 8)
        self.assertTrue(all(v == 4 for v in fams.values()))

    def test_generator_rejects_small_count(self):
        with self.assertRaises(Exception):
            generate_heldout48("t48", 3)

    def test_generator_rejects_bad_seeds(self):
        # Cycle 47 hunt F2, closed at build time in Cycle 48:
        # non-str / empty seeds raise instead of aliasing.
        for bad in (None, 123, 4.5, b"bytes", "", True):
            with self.assertRaises(TransferError):
                generate_heldout48(bad, 4)

    def test_generator_hash_pinned(self):
        path = os.path.join(os.path.dirname(__file__), "..",
                            "memory", "heldout48.py")
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(
            digest,
            "961c98c5293b7ef7fda8e6f61d2d1d79e4e9046991cbf5eb3edb3775bdfd7620")

    def test_classes_match_independent_oracle(self):
        # The grouping is computed from scratch, never only
        # counted; CANDIDATES are checked against it too.
        probes = ["ab cde", "fgh ij", "kl mno", "pq rs",
                  "tuv wx", "yz ab"]
        partition = {}
        for seq in itertools.product("RWU", repeat=4):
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

    def test_depth4_membership_differs_from_depth3(self):
        # The depth-invariance result is count-only: the
        # depth-4 candidate names are exactly these six,
        # and rev-chars / rev-words alone are NOT among
        # them (scope: depth 4, this operation set).
        self.assertEqual(
            set(CANDIDATES),
            {"identity", "rev-each", "upper", "upper-rev-chars",
             "upper-rev-words", "upper-rev-each"})
        self.assertNotIn("rev-chars", CANDIDATES)
        self.assertNotIn("rev-words", CANDIDATES)


class TestSolver48(unittest.TestCase):
    def test_candidates_are_six_distinct_functions(self):
        probe = "ab cde"
        outs = {fn(probe) for fn in CANDIDATES.values()}
        self.assertEqual(len(outs), 6)

    def test_discriminating_evidence_solves(self):
        ev = [("ab cde", _oracle_seq("RRRR", "ab cde")),
              ("fgh ij", _oracle_seq("RRRR", "fgh ij"))]
        self.assertEqual(solve_depth4_48(ev, "kl mno"), "kl mno")

    def test_rev_each_evidence_solves(self):
        ev = [("ab cde", _oracle_seq("RRRW", "ab cde"))]
        self.assertEqual(solve_depth4_48(ev, "kl mno"),
                         _oracle_seq("RRRW", "kl mno"))

    def test_no_evidence_abstains_on_generic_query(self):
        # Scope: generic queries. The six survivors disagree
        # on "ab cde", so no defaulting to identity.
        self.assertIsNone(solve_depth4_48([], "ab cde"))

    def test_no_evidence_fixed_point_query_answers_by_agreement(self):
        # Scope: fixed-point queries only -- every candidate
        # maps the query to itself, so the survivors-agree
        # rule answers with no evidence; forced under the
        # closed world.
        self.assertEqual(solve_depth4_48([], "!!!"), "!!!")
        self.assertEqual(solve_depth4_48([], "A A"), "A A")
        self.assertEqual(solve_depth4_48([], "111"), "111")

    def test_weak_evidence_disagreeing_query_abstains(self):
        self.assertIsNone(solve_depth4_48([("aa aa", "AA AA")],
                                          "ab cde"))
        self.assertIsNone(solve_depth4_48([("aa aa", "aa aa")],
                                          "ab cde"))

    def test_weak_evidence_agreeing_query_answers(self):
        self.assertEqual(solve_depth4_48([("aa aa", "AA AA")],
                                         "aa aa"), "AA AA")
        self.assertEqual(solve_depth4_48([("aa aa", "aa aa")],
                                         "aa aa"), "aa aa")

    def test_contradictory_evidence_abstains(self):
        ev = [("ab cde", "ab cde"), ("ab cde", "AB CDE")]
        self.assertIsNone(solve_depth4_48(ev, "ab cde"))

    def test_non_ascii_abstains(self):
        ev = [("ab cde", CANDIDATES["upper-rev-chars"]("ab cde"))]
        self.assertIsNone(solve_depth4_48(ev, "ﬁx yz"))
        self.assertIsNone(solve_depth4_48(
            [("ab cde", "EDC BA")], "straße feld"))

    def test_malformed_never_raises(self):
        for bad_ev, bad_q in [
                (None, "ab cde"), ("nope", "ab cde"),
                ([("ab",)], "ab cde"), ([(1, 2)], "ab cde"),
                ([], ""), ([], None), ({"a": 1}, "ab cde")]:
            self.assertIsNone(solve_depth4_48(bad_ev, bad_q))

    def test_guard_caps_and_iterators(self):
        ev = [("ab cde", "EDC BA")] * 4097
        self.assertIsNone(solve_depth4_48(ev, "kl mno"))
        self.assertIsNone(solve_depth4_48(
            [("ab cde", "EDC BA")], "x" * 4097))

        def raising():
            yield ("ab cde", "EDC BA")
            raise RuntimeError("boom")

        self.assertIsNone(solve_depth4_48(raising(), "kl mno"))


class TestMeasure48(unittest.TestCase):
    def test_all_claims_hold(self):
        r = measure48()
        self.assertTrue(r["all_claims_hold"], r["claims"])
        self.assertEqual(len(r["families"]), 8)

    def test_claims_recomputed_independently(self):
        items = generate_heldout48("recompute-48", 10)
        by_family = {}
        for it in items:
            ans = solve_depth4_48(list(it["evidence"]), it["query"])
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
            self.assertIsNone(solve_depth4_48([], q))

    def test_measure_dedup_key_includes_expected(self):
        # Hunt 48-B regression: in nondisc-disagree the
        # same (family, evidence, query) key could carry a
        # different expected value; it must count as its
        # own item, not be silently dropped as a duplicate.
        import memory.research48 as r48

        def fake(seed, count):
            exp = "AA AA" if seed == "s1" else "aa aa"
            return ({"id": "x", "family": "nondisc-disagree",
                     "evidence": (("aa aa", "AA AA"),),
                     "query": "aa aa", "expected": exp},)

        orig = r48.generate_heldout48
        r48.generate_heldout48 = fake
        try:
            r = measure48(seeds=("s1", "s2"), per_family=4)
        finally:
            r48.generate_heldout48 = orig
        self.assertEqual(r["duplicates_dropped"], 0)
        self.assertEqual(
            r["families"]["nondisc-disagree"]["total"], 2)

    def test_measure_rejects_bad_args(self):
        with self.assertRaises(TypeError):
            measure48(seeds="c48-1")
        with self.assertRaises(ValueError):
            measure48(per_family=3)
        with self.assertRaises(TypeError):
            measure48(seeds=[123, None])
        with self.assertRaises(TypeError):
            measure48(seeds=[])
        with self.assertRaises(TypeError):
            measure48(seeds=("dup-48", "dup-48"))


if __name__ == "__main__":
    unittest.main()
