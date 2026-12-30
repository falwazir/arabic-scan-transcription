#!/usr/bin/env python3
"""Test suite: replays tests/vectors.json and runs property checks.

Run from the skill root:  python3 tests/test_normalize.py
No dependencies beyond the stdlib.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

from normalize import normalize, PRESETS  # noqa: E402

failures = []


def check(name, got, expected):
    if got != expected:
        failures.append(
            "%s\n  expected: %r\n  got:      %r" % (name, expected, got)
        )


def main():
    with open(os.path.join(HERE, "vectors.json"), encoding="utf-8") as fh:
        vectors = json.load(fh)

    cases = vectors["cases"]

    # 1. Golden vectors
    for case in cases:
        kwargs = case.get("kwargs", {})
        got = normalize(case["input"], preset=case["preset"], **kwargs)
        check("vector:" + case["name"], got, case["expected"])

    # 2. Idempotency: f(f(x)) == f(x) for every preset over every input
    for preset in PRESETS:
        for case in cases:
            once = normalize(case["input"], preset=preset)
            twice = normalize(once, preset=preset)
            check("idempotent:%s:%s" % (preset, case["name"]), twice, once)

    # 3. Expected outputs are themselves fixed points of their config
    for case in cases:
        kwargs = case.get("kwargs", {})
        got = normalize(case["expected"], preset=case["preset"], **kwargs)
        check("fixed_point:" + case["name"], got, case["expected"])

    # 4. Non-Arabic pass-through (ASCII survives the aggressive preset)
    ascii_text = "The quick brown fox, 42 times! [OK]"
    check("ascii_passthrough_property",
          normalize(ascii_text, preset="aggressive"), ascii_text)

    # 5. Ordering invariant: NFKC-first means presentation-form tashkeel
    # is still stripped (U+FE77 is the presentation form of fathatan).
    check("nfkc_before_tashkeel",
          normalize("كتب\ufe77", preset="light"), "كتب")

    # 6. Error handling
    try:
        normalize("x", preset="nope")
        failures.append("bad preset did not raise")
    except ValueError:
        pass
    try:
        normalize("x", not_a_rule=True)
        failures.append("bad override did not raise")
    except TypeError:
        pass

    total = len(cases)
    if failures:
        print("FAIL — %d problem(s):\n" % len(failures))
        print("\n\n".join(failures))
        return 1
    print("OK — %d golden vectors + property checks passed" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
