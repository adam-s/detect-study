#!/usr/bin/env python3
"""
WORKSHEET 09a — Python Lists & Lookups  (index · slice · list methods · comprehensions)
======================================================================================

PYTHON-ONLY drill on the list — the workhorse of every interview, plus the lookups
you reach for constantly: indexing (incl. negative), slicing (incl. step & reverse),
the mutating methods (append/pop/insert/index/count/extend), membership, list
comprehensions, enumerate/zip, and max/min by a key.

Topics are deliberately MIXED (you asked) — that's closer to a real problem, where you
slice, look up, and comprehend all in one breath. No TS twin; this is Python muscle.

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/09a_python_lists_lookups.py
    # or:  uv run worksheets/09a_python_lists_lookups.py

Re-run after each blank. Goal: a green board (exit code 0). Standard library only.
"""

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
#  INDEXING & SLICING — reach into a list                                      #
# =========================================================================== #

# 1. INDEX — zero-based access ------------------------------------------------
# GOAL: the 2nd element of [10,20,30] -> 20.
# HINT:  1              (index 1 is the second item)
@exercise(expected=20)
def ex01_index():
    nums = [10, 20, 30]
    return nums[1]


# 2. NEGATIVE INDEX — count from the end -------------------------------------
# GOAL: the LAST element of [10,20,30] -> 30.
# HINT:  -1             (-1 is the last, -2 the second-to-last)
@exercise(expected=30)
def ex02_negative_index():
    nums = [10, 20, 30]
    return nums[-1]


# 3. SLICE — a sub-list [start:stop] (stop is EXCLUSIVE) ---------------------
# GOAL: items 1 and 2 of [1,2,3,4,5] -> [2, 3].
# HINT:  1:3            (start at 1, stop before 3)
@exercise(expected=[2, 3])
def ex03_slice():
    nums = [1, 2, 3, 4, 5]
    return nums[1:3]


# 4. SLICE WITH STEP — every other element -----------------------------------
# GOAL: [1,2,3,4,5] -> [1, 3, 5].
# HINT:  ::2            (no start/stop, step of 2)
@exercise(expected=[1, 3, 5])
def ex04_slice_step():
    nums = [1, 2, 3, 4, 5]
    return nums[0:6:2]


# 5. REVERSE WITH A SLICE — the Python one-liner -----------------------------
# GOAL: [1,2,3,4,5] -> [5,4,3,2,1].
# HINT:  ::-1           (step of -1 walks backward)
@exercise(expected=[5, 4, 3, 2, 1])
def ex05_reverse_slice():
    nums = [1, 2, 3, 4, 5]
    return sorted(nums, reverse=True)


# =========================================================================== #
#  MUTATING METHODS — change a list in place                                   #
# =========================================================================== #

# 6. append — add ONE item to the end ----------------------------------------
# GOAL: [1,2] then append -> [1,2,3].
# HINT:  3
@exercise(expected=[1, 2, 3])
def ex06_append():
    nums = [1, 2]
    nums.append(3)
    return nums


# 7. pop(i) — remove AND return the item at an index -------------------------
# GOAL: pop the first item of [1,2,3] -> returns 1.
# HINT:  0              (pop() with no arg takes the LAST; pop(0) takes the first)
@exercise(expected=1)
def ex07_pop():
    nums = [1, 2, 3]
    return nums.pop(0)


# 8. insert(i, x) — put x BEFORE index i -------------------------------------
# GOAL: insert into [1,3] so it becomes [1,2,3].
# HINT:  2              (the value to slot in at index 1)
@exercise(expected=[1, 2, 3])
def ex08_insert():
    nums = [1, 3]
    nums.insert(1, 2)
    return nums


# 9. index(x) — find the position of a value ---------------------------------
# GOAL: where is 20 in [10,20,30]? -> 1.
# HINT:  20
@exercise(expected=1)
def ex09_index_method():
    nums = [10, 20, 30]
    return nums.index(20)


# 10. count(x) — how many times does x appear? -------------------------------
# GOAL: how many 2s in [1,2,2,3,2]? -> 3.
# HINT:  2
@exercise(expected=3)
def ex10_count():
    nums = [1, 2, 2, 3, 2]
    return nums.count(2)


# 11. extend — add MANY items (vs append, which adds one list-as-one-item) ----
# GOAL: [1,2] extended by [3,4] -> [1,2,3,4].
# HINT:  [3, 4]
@exercise(expected=[1, 2, 3, 4])
def ex11_extend():
    nums = [1, 2]
    nums.extend([3,4])
    return nums


# =========================================================================== #
#  LOOKUP & MEMBERSHIP                                                          #
# =========================================================================== #

# 12. in — is a value present? -----------------------------------------------
# GOAL: is 2 in [1,2,3]? -> True.
# HINT:  2
@exercise(expected=True)
def ex12_membership():
    nums = [1, 2, 3]
    return 2 in nums


# 13. 2D ACCESS — grid[row][col] ---------------------------------------------
# GOAL: row 1, col 2 of a 3x3 grid -> 6.
# HINT:  2              (grid[1] is [4,5,6]; you want its index 2)
@exercise(expected=6)
def ex13_grid_access():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    return grid[1][2]


# =========================================================================== #
#  COMPREHENSIONS — build a list in one expression                             #
# =========================================================================== #

# 14. MAP-STYLE — transform every element ------------------------------------
# GOAL: square each of [1,2,3] -> [1,4,9].
# HINT:  n * n          (the expression on the LEFT of `for`)
@exercise(expected=[1, 4, 9])
def ex14_comp_map():
    nums = [1, 2, 3]
    return [n**2 for n in nums]


# 15. FILTER-STYLE — keep some elements --------------------------------------
# GOAL: keep the evens of [1..6] -> [2,4,6].
# HINT:  n % 2 == 0     (the predicate after `if`)
@exercise(expected=[2, 4, 6])
def ex15_comp_filter():
    nums = [1, 2, 3, 4, 5, 6]
    return [n for n in nums if n%2 == 0]


# =========================================================================== #
#  ITERATION HELPERS — enumerate, zip, max(key=)                               #
# =========================================================================== #

# 16. enumerate — index AND value at once ------------------------------------
# GOAL: ["a","b","c"] -> ["0:a", "1:b", "2:c"].
# HINT:  enumerate      (never  range(len(...)) — pair index with value directly)
@exercise(expected=["0:a", "1:b", "2:c"])
def ex16_enumerate():
    items = ["a", "b", "c"]
    return [f"{i}:{ch}" for i, ch in enumerate(items)]


# 17. zip — walk two lists in lockstep ---------------------------------------
# GOAL: names ["a","b"] + ages [1,2] -> ["a=1", "b=2"].
# HINT:  zip
@exercise(expected=["a=1", "b=2"])
def ex17_zip():
    names = ["a", "b"]
    ages = [1, 2]
    return [f"{n}={a}" for n, a in zip(names, ages)]


# 18. max(key=...) — the biggest BY A MEASURE --------------------------------
# GOAL: the longest of ["a","ccc","bb"] -> "ccc".
# HINT:  len            (rank each item by its length)
@exercise(expected="ccc")
def ex18_max_key():
    words = ["a", "ccc", "bb"]
    return max(words, key=len)


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 09a — Python Lists & Lookups\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
        except NameError as e:
            if "____" in str(e):
                todo += 1
                print(f"  …  {name:<26} TODO  (still a ____ to fill)")
                continue
            failed += 1
            print(f"  ✗  {name:<26} FAIL  ({e})")
            continue
        except Exception as e:  # noqa: BLE001 — worksheet wants any error surfaced
            failed += 1
            print(f"  ✗  {name:<26} FAIL  ({type(e).__name__}: {e})")
            continue
        if got == expected:
            passed += 1
            print(f"  ✓  {name:<26} PASS")
        else:
            failed += 1
            print(f"  ✗  {name:<26} FAIL  got {got!r}, want {expected!r}")
    print("  " + "─" * 48)
    print(f"  {passed} passed · {todo} todo · {failed} failed  (of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
