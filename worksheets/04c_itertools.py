#!/usr/bin/env python3
"""
WORKSHEET 04c — itertools  (the lazy iterator toolbox)
======================================================

A focused tour of the standard-library module you met in 04a (ex03's islice).
Every itertools function takes an iterable and returns a LAZY iterator — so these
compose into pipelines and work on huge / infinite sequences without building lists.

Grouped: infinite sources · slicing & stopping · combining · accumulate/map · grouping
· combinatorics. `groupby` and `chain` are the two that show up in the real pydantic-ai
source — see docs/pydantic/BASIC_PYTHON_PATTERNS.md §3 ("see BASIC §3").

(No TypeScript twin — itertools is a Python-stdlib thing; JS has only scattered analogs.)

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
Most results are wrapped in list(...) so you can SEE the lazy iterator's contents.
An unfilled  ____  raises NameError, caught and shown as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/04c_itertools.py
    # or:  uv run worksheets/04c_itertools.py

Re-run after each blank. Goal: a green board (exit code 0). Pure standard library.
"""
import itertools

# --------------------------------------------------------------------------- #
#  harness — you don't need to edit anything until the bottom                   #
# --------------------------------------------------------------------------- #
EXERCISES = []  # (name, fn, expected)


def exercise(expected):
    def deco(fn):
        EXERCISES.append((fn.__name__, fn, expected))
        return fn
    return deco


# =========================================================================== #
#  INFINITE SOURCES  (always bounded by islice/takewhile so they terminate)   #
# =========================================================================== #

# 1. count() — an endless counter; take the first 4 -------------------------
# GOAL: [0, 1, 2, 3].
# HINT:  itertools.count(0)
@exercise(expected=[0, 1, 2, 3])
def ex01_count():
    return list(itertools.islice(____, 4))


# 2. count(start, step) — stride the counter --------------------------------
# GOAL: [10, 15, 20, 25].
# HINT:  5
@exercise(expected=[10, 15, 20, 25])
def ex02_count_step():
    return list(itertools.islice(itertools.count(10, ____), 4))


# 3. cycle() — loop over an iterable forever; take 5 ------------------------
# GOAL: ["a","b","a","b","a"].
# HINT:  itertools.cycle("ab")
@exercise(expected=["a", "b", "a", "b", "a"])
def ex03_cycle():
    return list(itertools.islice(____, 5))


# 4. repeat(x, n) — the same value n times ----------------------------------
# GOAL: ["x","x","x"].
# HINT:  3
@exercise(expected=["x", "x", "x"])
def ex04_repeat():
    return list(itertools.repeat("x", ____))


# =========================================================================== #
#  SLICING & STOPPING                                                        #
# =========================================================================== #

# 5. islice(it, stop) — the lazy "[:n]" for any iterator --------------------
# GOAL: first 3 → [0, 1, 2].
# HINT:  3
@exercise(expected=[0, 1, 2])
def ex05_islice_stop():
    return list(itertools.islice(range(10), ____))


# 6. islice(it, start, stop) — a lazy middle slice --------------------------
# GOAL: indices 2,3,4 → [2, 3, 4].  (stop is exclusive)
# HINT:  2, 5
@exercise(expected=[2, 3, 4])
def ex06_islice_range():
    return list(itertools.islice(range(10), ____))


# 7. islice(it, start, stop, step) — a lazy strided slice -------------------
# GOAL: every other element → [0, 2, 4, 6, 8].
# HINT:  0, 10, 2
@exercise(expected=[0, 2, 4, 6, 8])
def ex07_islice_step():
    return list(itertools.islice(range(10), ____))


# 8. takewhile(pred, it) — take WHILE true, then stop -----------------------
# GOAL: from the endless counter, take while < 5 → [0,1,2,3,4].
# HINT:  lambda x: x < 5
@exercise(expected=[0, 1, 2, 3, 4])
def ex08_takewhile():
    return list(itertools.takewhile(____, itertools.count(0)))


# 9. dropwhile(pred, it) — DROP while true, then take the rest --------------
# GOAL: drop leading < 3, then take everything left → [3, 4, 1].
#       (note: once it stops dropping it stops checking — the trailing 1 stays!)
# HINT:  lambda x: x < 3
@exercise(expected=[3, 4, 1])
def ex09_dropwhile():
    return list(itertools.dropwhile(____, [0, 1, 2, 3, 4, 1]))


# 10. filterfalse(pred, it) — keep where the predicate is FALSE -------------
# GOAL: keep the odds → [1, 3, 5].
# HINT:  lambda x: x % 2 == 0
@exercise(expected=[1, 3, 5])
def ex10_filterfalse():
    return list(itertools.filterfalse(____, range(6)))


# 11. compress(data, selectors) — keep data where selector is truthy --------
# GOAL: keep "a" and "c" → ["a", "c"].
# HINT:  [1, 0, 1]
@exercise(expected=["a", "c"])
def ex11_compress():
    return list(itertools.compress(["a", "b", "c"], ____))


# =========================================================================== #
#  COMBINING                                                                 #
# =========================================================================== #

# 12. chain(*iters) — concatenate iterables into one stream (see BASIC §3) ---
# GOAL: [1, 2, 3, 4].
# HINT:  [3, 4]
@exercise(expected=[1, 2, 3, 4])
def ex12_chain():
    return list(itertools.chain([1, 2], ____))


# 13. chain.from_iterable — flatten one level of nesting --------------------
# GOAL: [[1,2],[3],[4,5]] → [1, 2, 3, 4, 5].
# HINT:  [[1, 2], [3], [4, 5]]
@exercise(expected=[1, 2, 3, 4, 5])
def ex13_chain_flatten():
    return list(itertools.chain.from_iterable(____))


# 14. zip_longest — zip uneven iterables, padding the gaps ------------------
# GOAL: [(1,"a"), (2,"b"), (3,"?")] — the missing letter is filled with "?".
# HINT:  "?"
@exercise(expected=[(1, "a"), (2, "b"), (3, "?")])
def ex14_zip_longest():
    return list(itertools.zip_longest([1, 2, 3], ["a", "b"], fillvalue=____))


# 15. pairwise(it) — consecutive overlapping pairs (3.10+) ------------------
# GOAL: [(1,2), (2,3), (3,4)].
# HINT:  [1, 2, 3, 4]
@exercise(expected=[(1, 2), (2, 3), (3, 4)])
def ex15_pairwise():
    return list(itertools.pairwise(____))


# =========================================================================== #
#  ACCUMULATE & MAP                                                          #
# =========================================================================== #

# 16. accumulate(it) — running totals ---------------------------------------
# GOAL: [1, 3, 6, 10].
# HINT:  [1, 2, 3, 4]
@exercise(expected=[1, 3, 6, 10])
def ex16_accumulate():
    return list(itertools.accumulate(____))


# 17. accumulate(it, func) — running fold with your own binary function -----
# GOAL: running MAXIMUM of [3,1,5,2] → [3, 3, 5, 5].
# HINT:  max
@exercise(expected=[3, 3, 5, 5])
def ex17_accumulate_func():
    return list(itertools.accumulate([3, 1, 5, 2], ____))


# 18. starmap(func, iter_of_tuples) — map when args are already tupled ------
# GOAL: cube each via pow(base, 3) → [1, 8, 27].
# HINT:  pow
@exercise(expected=[1, 8, 27])
def ex18_starmap():
    return list(itertools.starmap(____, [(1, 3), (2, 3), (3, 3)]))


# =========================================================================== #
#  GROUPING  (the input must already be sorted on the key — see BASIC §3)     #
# =========================================================================== #

# 19. groupby(it) — collapse CONSECUTIVE equal runs -------------------------
# GOAL: count each run in "aabccc" → {"a":2, "b":1, "c":3}.
# HINT:  itertools.groupby("aabccc")
@exercise(expected={"a": 2, "b": 1, "c": 3})
def ex19_groupby():
    return {key: len(list(group)) for key, group in ____}


# 20. groupby(it, key=...) — group by a derived key -------------------------
# GOAL: group words by first letter → {"a":["apple","avocado"], "b":["banana"]}.
#       (already sorted by first letter, which groupby requires)
# HINT:  lambda w: w[0]
@exercise(expected={"a": ["apple", "avocado"], "b": ["banana"]})
def ex20_groupby_key():
    words = ["apple", "avocado", "banana"]
    return {key: list(group) for key, group in itertools.groupby(words, key=____)}


# =========================================================================== #
#  COMBINATORICS                                                             #
# =========================================================================== #

# 21. product(a, b) — the cartesian product (every combination) -------------
# GOAL: [(0,"a"), (0,"b"), (1,"a"), (1,"b")].
# HINT:  ["a", "b"]
@exercise(expected=[(0, "a"), (0, "b"), (1, "a"), (1, "b")])
def ex21_product():
    return list(itertools.product([0, 1], ____))


# 22. combinations(it, r) — r-length picks, no order, no repeats ------------
# GOAL: all pairs from [1,2,3] → [(1,2), (1,3), (2,3)].
# HINT:  2
@exercise(expected=[(1, 2), (1, 3), (2, 3)])
def ex22_combinations():
    return list(itertools.combinations([1, 2, 3], ____))


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 04c — itertools\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
        except NameError as e:
            if "____" in str(e):
                todo += 1
                print(f"  …  {name:<24} TODO  (still a ____ to fill)")
                continue
            failed += 1
            print(f"  ✗  {name:<24} FAIL  ({e})")
            continue
        except Exception as e:  # noqa: BLE001 — worksheet wants any error surfaced
            failed += 1
            print(f"  ✗  {name:<24} FAIL  ({type(e).__name__}: {e})")
            continue
        if got == expected:
            passed += 1
            print(f"  ✓  {name:<24} PASS")
        else:
            failed += 1
            print(f"  ✗  {name:<24} FAIL  got {got!r}, want {expected!r}")
    print("  " + "─" * 48)
    print(f"  {passed} passed · {todo} todo · {failed} failed  (of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
