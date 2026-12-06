"""Cycle 50 tests -- depth-5 solving over three operations."""
import hashlib
import itertools
import os
import unittest

from memory.heldout50 import FUNCTION_CLASSES, generate_heldout50
from memory.research50 import CANDIDATES, measure50, solve_depth5_50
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


class TestFrozen50(unittest.TestCase):
    def test_classes_cover_243_sequences(self):
        seqs = [s for v in FUNCTION_CLASSES.values() for s in v]
        self.assertEqual(len(seqs), 243)
        self.assertEqual(len(set(seqs)), 243)
        self.assertTrue(all(len(s) == 5 for s in seqs))

    def test_generator_families(self):
        items = generate_heldout50("t50", 4)
        fams = {}
        for it in items:
            fams[it["family"]] = fams.get(it["family"], 0) + 1
        self.assertEqual(len(fams), 8)
        self.assertTrue(all(v == 4 for v in fams.values()))

    def test_generator_rejects_small_count(self):
        with self.assertRaises(Exception):
            generate_heldout50("t50", 3)

    def test_generator_rejects_bad_seeds(self):
        # Cycle 47 hunt F2, closed at build time in Cycle 48:
        # non-str / empty seeds raise instead of aliasing.
        for bad in (None, 123, 4.5, b"bytes", "", True):
            with self.assertRaises(TransferError):
                generate_heldout50(bad, 4)

    def test_generator_hash_pinned(self):
        path = os.path.join(os.path.dirname(__file__), "..",
                            "memory", "heldout50.py")
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(
            digest,
            "b5fd51d3b1bd6f34f9e2bf5155b08a4a775eac5545519ef3a4b2e4f6d745ac4a")

    def test_classes_match_independent_oracle(self):
        # The grouping is computed from scratch, never only
        # counted; CANDIDATES are checked against it too.
        probes = ["ab cde", "fgh ij", "kl mno", "pq rs",
                  "tuv wx", "yz ab"]
        partition = {}
        for seq in itertools.product("RWU", repeat=5):
            key = tuple(_oracle_seq(seq, p) for p in probes)
            partition.setdefault(key, set()).add("".join(seq))
        oracle_classes = {frozenset(v) for v in partition.values()}
        self.assertEqual(len(oracle_classes), 6)
        self.assertEqual(
            oracle_classes,
            {frozenset(v) for v in FUNCTION_CLASSES.values()})
        for name, seqs in FUNCTION_CLASSES.items():
            for seq in seqs:
                for p in probes:
                    self.assertEqual(CANDIDATES[name](p),
                                     _oracle_seq(seq, p),
                                     (name, seq, p))

    def test_depth5_membership_rotates_back_to_depth3(self):
        # The pre-registered Cycle 50 prediction: count
        # stays six and membership returns to the depth-3
        # set. Candidate names are exactly these six;
        # identity / rev-each alone are NOT among them
        # (scope: depth 5, this operation set).
        self.assertEqual(
            set(CANDIDATES),
            {"rev-chars", "rev-words", "upper",
             "upper-rev-chars", "upper-rev-words",
             "upper-rev-each"})
        self.assertNotIn("identity", CANDIDATES)
        self.assertNotIn("rev-each", CANDIDATES)
        # Compared against Cycle 46 itself, not only a
        # literal: name sets match once Cycle 46's
        # "upper-both" label is mapped to "upper-rev-each",
        # and each same-named function agrees with its
        # Cycle 46 counterpart on varied probes.
        from memory.research46 import CANDIDATES as C46
        mapped = {"upper-rev-each" if n == "upper-both" else n
                  for n in C46}
        self.assertEqual(set(CANDIDATES), mapped)
        probes = ["ab cde", "fgh ij", "a bb", "ccc d",
                  "ab ab", "xyz w", "p qq rrr"]
        for n46, f46 in C46.items():
            n50 = "upper-rev-each" if n46 == "upper-both" else n46
            for p in probes:
                self.assertEqual(CANDIDATES[n50](p), f46(p),
                                 (n50, p))
        # And against Cycle 48 (even depth): the non-upper
        # membership must DIFFER -- rotation, not stasis.
        from memory.research48 import CANDIDATES as C48
        self.assertNotEqual(
            {n for n in CANDIDATES if not n.startswith("upper")},
            {n for n in C48 if not n.startswith("upper")})


class TestSolver50(unittest.TestCase):
    def test_candidates_are_six_distinct_functions(self):
        probe = "ab cde"
        outs = {fn(probe) for fn in CANDIDATES.values()}
        self.assertEqual(len(outs), 6)

    def test_discriminating_evidence_solves(self):
        ev = [("ab cde", _oracle_seq("RRRRR", "ab cde")),
              ("fgh ij", _oracle_seq("RRRRR", "fgh ij"))]
        self.assertEqual(solve_depth5_50(ev, "kl mno"), "onm lk")

    def test_rev_words_evidence_solves(self):
        # RRRRW is in the rev-words class at depth 5.
        ev = [("ab cde", _oracle_seq("RRRRW", "ab cde"))]
        self.assertEqual(solve_depth5_50(ev, "kl mno"),
                         _oracle_seq("RRRRW", "kl mno"))
        self.assertEqual(solve_depth5_50(ev, "kl mno"), "mno kl")

    def test_no_evidence_abstains_on_generic_query(self):
        # Scope: generic queries. The six survivors disagree
        # on "ab cde", so no defaulting to identity.
        self.assertIsNone(solve_depth5_50([], "ab cde"))

    def test_no_evidence_fixed_point_query_answers_by_agreement(self):
        # Scope: fixed-point queries only -- every candidate
        # maps the query to itself, so the survivors-agree
        # rule answers with no evidence; forced under the
        # closed world.
        self.assertEqual(solve_depth5_50([], "!!!"), "!!!")
        self.assertEqual(solve_depth5_50([], "A A"), "A A")
        self.assertEqual(solve_depth5_50([], "111"), "111")

    def test_weak_evidence_disagreeing_query_abstains(self):
        self.assertIsNone(solve_depth5_50([("aa aa", "AA AA")],
                                          "ab cde"))
        self.assertIsNone(solve_depth5_50([("aa aa", "aa aa")],
                                          "ab cde"))

    def test_weak_evidence_agreeing_query_answers(self):
        self.assertEqual(solve_depth5_50([("aa aa", "AA AA")],
                                         "aa aa"), "AA AA")
        self.assertEqual(solve_depth5_50([("aa aa", "aa aa")],
                                         "aa aa"), "aa aa")

    def test_contradictory_evidence_abstains(self):
        ev = [("ab cde", "ab cde"), ("ab cde", "AB CDE")]
        self.assertIsNone(solve_depth5_50(ev, "ab cde"))

    def test_non_ascii_abstains(self):
        ev = [("ab cde", CANDIDATES["upper-rev-chars"]("ab cde"))]
        self.assertIsNone(solve_depth5_50(ev, "ﬁx yz"))
        self.assertIsNone(solve_depth5_50(
            [("ab cde", "EDC BA")], "straße feld"))

    def test_malformed_never_raises(self):
        for bad_ev, bad_q in [
                (None, "ab cde"), ("nope", "ab cde"),
                ([("ab",)], "ab cde"), ([(1, 2)], "ab cde"),
                ([], ""), ([], None), ({"a": 1}, "ab cde")]:
            self.assertIsNone(solve_depth5_50(bad_ev, bad_q))

    def test_guard_caps_and_iterators(self):
        ev = [("ab cde", "EDC BA")] * 4097
        self.assertIsNone(solve_depth5_50(ev, "kl mno"))
        self.assertIsNone(solve_depth5_50(
            [("ab cde", "EDC BA")], "x" * 4097))

        def raising():
            yield ("ab cde", "EDC BA")
            raise RuntimeError("boom")

        self.assertIsNone(solve_depth5_50(raising(), "kl mno"))


class TestMeasure50(unittest.TestCase):
    def test_all_claims_hold(self):
        r = measure50()
        self.assertTrue(r["all_claims_hold"], r["claims"])
        self.assertEqual(len(r["families"]), 8)

    def test_claims_recomputed_independently(self):
        items = generate_heldout50("recompute-50", 10)
        by_family = {}
        for it in items:
            ans = solve_depth5_50(list(it["evidence"]), it["query"])
            by_family.setdefault(it["family"], []).append(
                (ans, it["expected"]))
        for it in items:
            if it["family"].startswith("nondisc-"):
                survivors = [
                    fn for fn in CANDIDATES.values()
                    if all(fn(s) == d for s, d in it["evidence"])]
                self.assertTrue(survivors, it["family"])
                self.assertTrue(any(
                    fn(it["query"]) == it["expected"]
                    for fn in survivors), it["family"])
            if it["family"].startswith("disc-"):
                fn = CANDIDATES[it["family"][len("disc-"):]]
                self.assertEqual(it["expected"], fn(it["query"]))
                for s, d in it["evidence"]:
                    self.assertEqual(fn(s), d)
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
            self.assertIsNone(solve_depth5_50([], q))

    def test_measure_dedup_key_includes_expected(self):
        # Cycle 48 hunt regression, carried forward: in nondisc-disagree the
        # same (family, evidence, query) key could carry a
        # different expected value; it must count as its
        # own item, not be silently dropped as a duplicate.
        import memory.research50 as r50

        def fake(seed, count):
            exp = "AA AA" if seed == "s1" else "aa aa"
            return ({"id": "x", "family": "nondisc-disagree",
                     "evidence": (("aa aa", "AA AA"),),
                     "query": "aa aa", "expected": exp},)

        orig = r50.generate_heldout50
        r50.generate_heldout50 = fake
        try:
            r = measure50(seeds=("s1", "s2"), per_family=4)
        finally:
            r50.generate_heldout50 = orig
        self.assertEqual(r["duplicates_dropped"], 0)
        self.assertEqual(
            r["families"]["nondisc-disagree"]["total"], 2)

    def test_measure_detects_corrupt_nondisc_expected(self):
        # Hunt 50-A/B F1 regression: corrupting every
        # nondisc-disagree expected to an impossible value
        # must break all_claims_hold (before the fix it
        # did not -- the disagree claim never checked
        # expected).
        import memory.research50 as r50

        orig = r50.generate_heldout50

        def fake(seed, count):
            out = []
            for it in orig(seed, count):
                if it["family"] == "nondisc-disagree":
                    it = {**it, "expected": "ZZ ZZ"}
                out.append(it)
            return tuple(out)

        r50.generate_heldout50 = fake
        try:
            r = measure50(seeds=("s1",), per_family=4)
        finally:
            r50.generate_heldout50 = orig
        self.assertFalse(r["all_claims_hold"])
        self.assertFalse(r["claims"]["nondisc_correspondence"])

    def test_measure_rejects_bad_args(self):
        with self.assertRaises(TypeError):
            measure50(seeds="c50-1")
        with self.assertRaises(ValueError):
            measure50(per_family=3)
        with self.assertRaises(TypeError):
            measure50(seeds=[123, None])
        with self.assertRaises(TypeError):
            measure50(seeds=[])
        with self.assertRaises(TypeError):
            measure50(seeds=("dup-50", "dup-50"))


if __name__ == "__main__":
    unittest.main()
