"""Cycle 43 -- frozen generators for evidence-gated string solving.

Written and hashed before any measurement. Five families:
disc-* (supplied evidence leaves exactly one candidate
standing; queries are discriminating forms),
nondisc-disagree (evidence leaves the two reversal
candidates standing and the query separates them --
abstention is the only correct behaviour), nondisc-agree
(evidence non-discriminating and the query is a form the
survivors agree on). Every generator verifies its own
construction against the candidate functions before
emitting an item.
"""

from __future__ import annotations

import random


def _reverse_chars(s):
    return s[::-1]


def _reverse_words(s):
    return " ".join(reversed(s.split(" ")))


def _upper(s):
    return s.upper()


CANDIDATES = {"reverse-chars": _reverse_chars,
              "reverse-words": _reverse_words,
              "upper": _upper}

_WORDS = ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op")


def _query(rng):
    return " ".join(rng.choice(_WORDS) for _ in range(2))


def _survivors(evidence):
    out = []
    for name, fn in CANDIDATES.items():
        if all(fn(src) == dst for src, dst in evidence):
            out.append(name)
    return out


def _disc_item(rng, target):
    fn = CANDIDATES[target]
    src = _query(rng)
    evidence = [(src, fn(src))]
    if _survivors(evidence) != [target]:
        return None
    query = _query(rng)
    if query == src:
        # A query equal to the evidence source is solvable
        # by copying the episode, not by applying the
        # transformation -- a held-out leak (hunt B-1).
        return None
    vals = {f(query) for f in CANDIDATES.values()}
    if len(vals) != 3:
        return None
    return {"evidence": evidence, "query": query,
            "expected": fn(query)}


import string

_PAL_WORDS = tuple(
    [a * 2 for a in string.ascii_lowercase]
    + [a + b + a for a in string.ascii_lowercase
       for b in string.ascii_lowercase])


def _nondisc_evidence(rng):
    # Three palindromic words: reverse-chars and
    # reverse-words produce the same output on it, upper
    # does not -- so exactly those two candidates survive.
    src = " ".join(rng.choice(_PAL_WORDS) for _ in range(3))
    return [(src, _reverse_chars(src))]


def _nondisc_disagree_item(rng):
    evidence = _nondisc_evidence(rng)
    if set(_survivors(evidence)) != {"reverse-chars", "reverse-words"}:
        return None
    query = _query(rng)
    if query == evidence[0][0]:
        return None
    if _reverse_chars(query) == _reverse_words(query):
        return None
    return {"evidence": evidence, "query": query, "expected": None}


def _nondisc_agree_item(rng):
    evidence = _nondisc_evidence(rng)
    if set(_survivors(evidence)) != {"reverse-chars", "reverse-words"}:
        return None
    query = " ".join(rng.choice(_PAL_WORDS) for _ in range(3))
    if query == evidence[0][0]:
        return None
    if _reverse_chars(query) != _reverse_words(query):
        return None
    return {"evidence": evidence, "query": query,
            "expected": _reverse_chars(query)}


_BUILDERS = {"disc-reverse-chars": lambda r: _disc_item(r, "reverse-chars"),
             "disc-reverse-words": lambda r: _disc_item(r, "reverse-words"),
             "disc-upper": lambda r: _disc_item(r, "upper"),
             "nondisc-disagree": _nondisc_disagree_item,
             "nondisc-agree": _nondisc_agree_item}

FAMILIES = tuple(_BUILDERS)


def generate_heldout43(seed, per_family=20):
    rng = random.Random(seed)
    items = {fam: [] for fam in FAMILIES}
    guard = 0
    while any(len(v) < per_family for v in items.values()):
        guard += 1
        if guard > 100000:
            raise RuntimeError("generator failed to fill families")
        for fam, build in _BUILDERS.items():
            if len(items[fam]) >= per_family:
                continue
            item = build(rng)
            if item is not None:
                items[fam].append(item)
    return items
