#!/usr/bin/env python3
"""
WORKSHEET 03a — Python Basics  (control flow · loops · strings · functions · arrays · reduce)
============================================================================================

A back-to-the-fundamentals review. This file is the TWIN of 03b_typescript_basics.ts —
same 24 exercises, same order, same expected answers — so you can do one, then the other,
and SEE how Python and TypeScript say the same thing differently
(comprehension vs `.map`, `functools.reduce` vs `.reduce`, `f"{x}"` vs `` `${x}` ``).

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
Read the GOAL and HINT, then write it from memory.

The file ALWAYS runs — an unfilled  ____  raises NameError, which the harness catches and
reports as TODO. Running it prints a scoreboard:
    ✓ PASS  you got it right
    … TODO  still a  ____  here (not done yet)
    ✗ FAIL  you filled it in but the answer is wrong (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/03a_python_basics.py
    # or:  uv run worksheets/03a_python_basics.py

Re-run after each blank you fill. Goal: turn the whole board green (exit code 0).

More idiomatic, deeper versions of these live in
docs/pydantic/BASIC_PYTHON_PATTERNS.md (cited per-exercise as "see BASIC §n").
"""
from functools import reduce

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
#  CONTROL FLOW                                                                #
# =========================================================================== #

# 1. if / elif / else — classify a number's sign -----------------------------
# GOAL: sign(-5) returns "neg". Fill the FIRST condition.
# HINT:  n < 0          (see BASIC §4 — guard clauses / early return)
@exercise(expected="neg")
def ex01_if_elif_else():
    def sign(n):
        if n < 0:
            return "neg"
        if n == 0:
            return "zero"
        return "pos"
    return sign(-5)


# 2. TERNARY — one-line conditional value ------------------------------------
# GOAL: label 4 as "even".
# HINT:  n % 2 == 0      (see BASIC §4)
@exercise(expected="even")
def ex02_ternary():
    n = 4
    return "even" if n % 2 == 0 else "odd"


# 3. GUARD CLAUSE — bail early on a bad input --------------------------------
# GOAL: dividing by zero returns 0 instead of crashing.
# HINT:  0
@exercise(expected=0)
def ex03_guard():
    def safe_div(a, b):
        if b == 0:
            return 0
        return a / b
    return safe_div(10, 0)

# 4. match / case — dispatch on a value (Python 3.10+) -----------------------
# GOAL: an unknown day code falls through to "?".
# HINT:  "?"            (case _ is the wildcard/default)
@exercise(expected="?")
def ex04_match():
    def day(code):
        match code:
            case 1:
                return "Mon"
            case 2:
                return "Tue"
            case _:
                return "?"
    return day(9)


# =========================================================================== #
#  LOOPS                                                                       #
# =========================================================================== #

# 5. for + ACCUMULATE — sum a list by hand -----------------------------------
# GOAL: total of [1,2,3] is 6.
# HINT:  total + n
@exercise(expected=6)
def ex05_for_sum():
    nums = [1, 2, 3]
    total = 0
    for n in nums:
        total = total + n
    return total


# 6. while — repeat until a condition flips ----------------------------------
# GOAL: collect [5,4,3,2,1]. (the n -= 1 keeps it from looping forever)
# HINT:  n
@exercise(expected=[5, 4, 3, 2, 1])
def ex06_while():
    n = 5
    out = []
    while n > 0:
        out.append(n)
        n -= 1
    return out


# 7. enumerate — index AND value together ------------------------------------
# GOAL: "0:a,1:b,2:c".
# HINT:  f"{i}:{ch}"     (never range(len(...)) — see BASIC §2)
@exercise(expected="0:a,1:b,2:c")
def ex07_enumerate():
    items = ["a", "b", "c"]
    parts = []
    for i, ch in enumerate(items):
        parts.append(f"{i}:{ch}")
    return ",".join(parts)


# 8. continue — skip items mid-loop ------------------------------------------
# GOAL: keep only the non-negative numbers → [1,3,5].
# HINT:  n
@exercise(expected=[1, 3, 5])
def ex08_continue():
    nums = [1, -2, 3, -4, 5]
    kept = []
    for n in nums:
        if n < 0:
            continue
        kept.append(n)
    return kept


# =========================================================================== #
#  STRING METHODS                                                             #
# =========================================================================== #

# 9. split — string → list ----------------------------------------------------
# GOAL: ["a","b","c"].
# HINT:  s.split(",")
@exercise(expected=["a", "b", "c"])
def ex09_split():
    s = "a,b,c"
    return s.split(",")


# 10. join — list → string ----------------------------------------------------
# GOAL: "a-b-c".
# HINT:  "-".join(parts)     (see BASIC §2 — build strings without += )
@exercise(expected="a-b-c")
def ex10_join():
    parts = ["a", "b", "c"]
    return "-".join(parts)


# 11. strip + lower — normalize ----------------------------------------------
# GOAL: "  HeLLo  " → "hello".
# HINT:  s.strip().lower()   (methods chain left-to-right)
@exercise(expected="hello")
def ex11_strip_lower():
    s = "  HeLLo  "
    return s.strip().lower()


# 12. replace — swap a substring ---------------------------------------------
# GOAL: "foo bar" → "foo baz".
# HINT:  s.replace("bar", "baz")
@exercise(expected="foo baz")
def ex12_replace():
    s = "foo bar"
    return s.replace("bar", "baz")


# 13. slice — first 3 characters ---------------------------------------------
# GOAL: "typescript" → "typ".
# HINT:  s[:3]               (see BASIC §7 — slicing)
@exercise(expected="typ")
def ex13_slice():
    s = "typescript"
    return s[:3]


# =========================================================================== #
#  FUNCTIONS                                                                  #
# =========================================================================== #

# 14. DEFAULT ARGUMENT --------------------------------------------------------
# GOAL: greet("Sam") uses the default greeting → "Hi, Sam!".
# HINT:  "Hi"
@exercise(expected="Hi, Sam!")
def ex14_default_arg():
    def greet(name, greeting="Hi"):
        return f"{greeting}, {name}!"
    return greet("Sam")


# 15. *args — variable number of arguments ------------------------------------
# GOAL: total(1,2,3) → 6.
# HINT:  1, 2, 3
@exercise(expected=6)
def ex15_args():
    def total(*nums):
        return sum(nums)
    return total(1, 2, 3)


# 16. lambda + HIGHER-ORDER — pass a function as a value ----------------------
# GOAL: apply the "square" function to 4 → 16.
# HINT:  lambda y: y * y
@exercise(expected=16)
def ex16_lambda():
    def apply(fn, x):
        return fn(x)
    return apply(lambda y: y ** 2, 4)


# 17. CLOSURE — an inner function that remembers `n` -------------------------
# GOAL: make_adder(5) then add 10 → 15.
# HINT:  n          (the inner add() closes over the outer n)
@exercise(expected=15)
def ex17_closure():
    def make_adder(n):
        def add(x):
            return x + n
        return add
    add5 = make_adder(5)
    return add5(10)


# =========================================================================== #
#  ARRAY / LIST METHODS  (+ reduce)                                           #
# =========================================================================== #

# 18. map — transform every element ------------------------------------------
# GOAL: double each → [2,4,6].
# HINT:  list(map(lambda x: x * 2, nums))     (or a comprehension)
@exercise(expected=[2, 4, 6])
def ex18_map():
    nums = [1, 2, 3]
    return list(map(lambda x: x * 2, nums))


# 19. filter — keep some elements --------------------------------------------
# GOAL: positives only → [2,4].
# HINT:  list(filter(lambda x: x > 0, nums))
@exercise(expected=[2, 4])
def ex19_filter():
    nums = [-1, 2, -3, 4]
    return list(filter(lambda x: x > 0, nums))


# 20. reduce — collapse a list to one value ----------------------------------
# GOAL: product of [1,2,3,4] → 24.
# HINT:  lambda a, b: a * b      (functools.reduce, imported up top)
@exercise(expected=24)
def ex20_reduce_product():
    nums = [1, 2, 3, 4]
    return reduce(lambda a, b: a * b, nums)


# 21. reduce — build a dict (group by parity) --------------------------------
# GOAL: {"odd":[1,3,5], "even":[2,4,6]}.
# HINT:  "even" if n % 2 == 0 else "odd"     (the bucket key for n)
@exercise(expected={"odd": [1, 3, 5], "even": [2, 4, 6]})
def ex21_reduce_group():
    nums = [1, 2, 3, 4, 5, 6]

    def grouper(acc, n):
        key = "even" if n % 2 == 0 else "odd"
        acc.setdefault(key, []).append(n)
        return acc

    return reduce(grouper, nums, {})  # {} is the initial accumulator


# 22. sorted(key=...) — order by a derived measure ---------------------------
# GOAL: sort words by length → ["a","bb","ccc"].
# HINT:  len            (see BASIC §2 — sorted with key=)
@exercise(expected=["a", "bb", "ccc"])
def ex22_sorted_key():
    words = ["ccc", "a", "bb"]
    return sorted(words, key=len)


# 23. any() — is there at least one? -----------------------------------------
# GOAL: True if any number is negative.
# HINT:  n < 0 for n in nums     (a generator expression, no brackets)
@exercise(expected=True)
def ex23_any():
    nums = [1, -2, 3]
    return any(n < 0 for n in nums)


# 24. flatten — list of lists → one list -------------------------------------
# GOAL: [[1,2],[3],[4,5]] → [1,2,3,4,5].
# HINT:  [x for row in m for x in row]    (or sum(m, []))
@exercise(expected=[1, 2, 3, 4, 5])
def ex24_flatten():
    m = [[1, 2], [3], [4, 5]]
    return [x for row in m for x in row]


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 03a — Python Basics\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
        except NameError as e:
            if "____" in str(e):
                todo += 1
                print(f"  …  {name:<22} TODO  (still a ____ to fill)")
                continue
            failed += 1
            print(f"  ✗  {name:<22} FAIL  ({e})")
            continue
        except Exception as e:  # noqa: BLE001 — worksheet wants any error surfaced
            failed += 1
            print(f"  ✗  {name:<22} FAIL  ({type(e).__name__}: {e})")
            continue
        if got == expected:
            passed += 1
            print(f"  ✓  {name:<22} PASS")
        else:
            failed += 1
            print(f"  ✗  {name:<22} FAIL  got {got!r}, want {expected!r}")
    print("  " + "─" * 48)
    print(f"  {passed} passed · {todo} todo · {failed} failed  (of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
