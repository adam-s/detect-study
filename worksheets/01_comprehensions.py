#!/usr/bin/env python3
"""
WORKSHEET 01 — Comprehensions  (the most-tested Python-screen skill)
====================================================================

The rule the pydantic-ai codebase follows: a comprehension should *transform or
filter*. If it has side effects or won't fit on a readable line or two, use a loop.

HOW TO USE THIS FILE
--------------------
Each exercise below has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
Read the GOAL and HINT, then write the comprehension from memory.

The file ALWAYS runs — it never crashes on an unfilled blank. Running it prints a
scoreboard:
    ✓ PASS  you got it right
    … TODO  still a  ____  here (not done yet)
    ✗ FAIL  you filled it in but the answer is wrong (the diff is shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/01_comprehensions.py
    # or, if you use uv:
    uv run worksheets/01_comprehensions.py

Re-run after each blank you fill. Goal: turn the whole board green (exit code 0).
Pure standard library — no installs, no imports needed.

Each exercise cites where this exact pattern lives in the real pydantic-ai source
(base path: /Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/)
so you can go read the grown-up version after you write the toy one.
"""

# --------------------------------------------------------------------------- #
#  harness — you don't need to edit anything below this line until the bottom  #
# --------------------------------------------------------------------------- #
EXERCISES = []  # (name, fn, expected)


def exercise(expected):
    """Register an exercise with its expected return value."""
    def deco(fn):
        EXERCISES.append((fn.__name__, fn, expected))
        return fn
    return deco


# =========================================================================== #
#  THE EXERCISES — fill in every  ____                                         #
# =========================================================================== #

# 1. LIST COMPREHENSION — map -------------------------------------------------
# GOAL: a list of the squares of each number.
# HINT: [ <expr using n> for n in nums ]
# real: ext/langchain.py:71  →  [tool_from_langchain(tool) for tool in tools]
@exercise(expected=[1, 4, 9, 16])
def ex01_map():
    nums = [1, 2, 3, 4]
    return [x**2 for x in nums]


# 2. LIST COMPREHENSION — filter only ----------------------------------------
# GOAL: keep only the positive numbers (> 0), in order.
# HINT: [ n for n in nums if <keep?> ]
@exercise(expected=[1, 2, 3])
def ex02_filter():
    nums = [-2, -1, 0, 1, 2, 3]
    return [x for x in nums if x > 0]


# 3. LIST COMPREHENSION — map + filter ---------------------------------------
# GOAL: UPPER-CASE every non-empty word; drop the empty strings.
# HINT: [ w.upper() for w in words if <w is non-empty?> ]
@exercise(expected=["HI", "YO"])
def ex03_map_filter():
    words = ["hi", "", "yo", ""]
    return [x.upper() for x in words if x != ""]


# 4. LIST COMPREHENSION — transform via method -------------------------------
# GOAL: strip the surrounding whitespace off each string.
# HINT: str has a .strip() method.
@exercise(expected=["a", "b", "c"])
def ex04_method():
    raw = ["  a ", " b", "c  "]
    return [x.strip() for x in raw]


# 5. DICT COMPREHENSION — build a lookup -------------------------------------
# GOAL: map each name to its length, e.g. "amy" -> 3.
# HINT: { key: value for name in names }
@exercise(expected={"amy": 3, "bob": 3, "cyd": 3})
def ex05_dict_lookup():
    names = ["amy", "bob", "cyd"]
    return { x: len(x) for x in names}


# 6. DICT COMPREHENSION — filter out None values -----------------------------
# GOAL: keep only the items whose value is not None.
# HINT: { k: v for k, v in raw.items() if <v is present?> }
# real: usage.py:175  →  {k: v for k, v in extracted_usage.__dict__.items() if v is not None}
@exercise(expected={"a": 1, "c": 3})
def ex06_dict_drop_none():
    raw = {"a": 1, "b": None, "c": 3}
    return {k: v for k,v in raw.items() if v is not None}


# 7. DICT COMPREHENSION — invert a dict --------------------------------------
# GOAL: swap keys and values, so {"a": 1} becomes {1: "a"}.
# HINT: { v: k for k, v in d.items() }
@exercise(expected={1: "a", 2: "b", 3: "c"})
def ex07_invert():
    d = {"a": 1, "b": 2, "c": 3}
    return {v: k for k,v in d.items()}


# 8. DICT COMPREHENSION — zip two lists --------------------------------------
# GOAL: pair each name with its age: {"amy": 30, "bob": 40}.
# HINT: zip(names, ages) yields (name, age) pairs.
# real: _output.py:1116  →  zip(self._processors.keys(), json_schemas)
@exercise(expected={"amy": 30, "bob": 40})
def ex08_zip():
    names = ["amy", "bob"]
    ages = [30, 40]
    return {k: v for k,v in zip(names, ages)}


# 9. SET COMPREHENSION — collect unique derived values -----------------------
# GOAL: the set of distinct FIRST letters across the words.
# HINT: { w[0] for w in words }  — a set drops duplicates for you.
@exercise(expected={"a", "b", "c"})
def ex09_set_first_letters():
    words = ["apple", "avocado", "banana", "cherry", "carrot"]
    return {w[0] for w in words}


# 10. SET COMPREHENSION — dedupe an id ---------------------------------------
# GOAL: the set of unique user ids seen across the rows.
# HINT: each row is a dict; row["user_id"] is the id.
# real: tools.py:300  →  {c.tool_call_id for c in self.approvals}
@exercise(expected={1, 2})
def ex10_set_ids():
    rows = [{"user_id": 1}, {"user_id": 2}, {"user_id": 1}]
    return {x["user_id"] for x in rows}


# 11. GENERATOR EXPRESSION + any() — short-circuit "is there one?" ------------
# GOAL: True if ANY number is negative.
# HINT: any( <n is negative?> for n in nums )  — no [ ] brackets, just ( ).
# real: toolsets/_tool_search.py:411  →  if not any(q.strip() for q in queries)
@exercise(expected=True)
def ex11_any():
    nums = [3, 5, -1, 2]
    return any(x<0 for x in nums)


# 12. GENERATOR EXPRESSION + all() — "are they all?" --------------------------
# GOAL: True only if EVERY word is non-empty.
# HINT: all( <w non-empty?> for w in words )
# real: toolsets/combined.py:50  →  all(new is old for new, old in zip(...))
@exercise(expected=True)
def ex12_all():
    words = ["a", "b", "c"]
    return all(x != "" for x in words)


# 13. GENERATOR EXPRESSION + sum() — total without a temp list ----------------
# GOAL: the sum of the lengths of all the words (here: 2+3+1 = 6).
# HINT: sum( len(w) for w in words )
@exercise(expected=6)
def ex13_sum():
    words = ["ab", "cde", "f"]
    return sum(len(x) for x in words)


# 14. GENERATOR EXPRESSION + str.join() — build a string, no += loop ----------
# GOAL: a comma-separated string "1,2,3".  Note: the items are ints, so str() them.
# HINT: ",".join( str(n) for n in nums )
# real: _utils.py:766  →  ', '.join(f'`{k}`' for k in _kwargs.keys())
@exercise(expected="1,2,3")
def ex14_join():
    nums = [1, 2, 3]
    return ",".join(str(n) for n in nums)


# 15. max(..., key=...) — pick the extreme by a derived measure --------------
# GOAL: the longest word.
# HINT: max(words, key=____)  — key is a function; len is one.
# real: messages.py:1545  →  sorted(parts, key=lambda p: p.dynamic)
@exercise(expected="abcd")
def ex15_max_key():
    words = ["a", "abcd", "ab"]
    return max(words, key=lambda w: len(w))


# 16. WALRUS (:=) IN A LIST COMP — compute once, test, and keep ---------------
# GOAL: look each key up in `prices`; keep the prices that exist (skip missing).
#       keys "a","b","c" against {"a":10,"c":30}  ->  [10, 30]
# HINT: [ v for k in keys if (v := prices.get(k)) is not None ]
@exercise(expected=[10, 30])
def ex16_walrus_list():
    prices = {"a": 10, "c": 30}
    keys = ["a", "b", "c"]
    return [ prices[k] for k in keys if (v := prices.get(k) is not None)]


# 17. WALRUS (:=) IN A DICT COMP — the lookup-or-skip pattern -----------------
# GOAL: for each attr, include attr -> its value, but only if the value exists.
#       attrs ["x","y","z"] against {"x":1,"z":3}  ->  {"x":1, "z":3}
# HINT: { a: v for a in attrs if (v := src.get(a)) is not None }
# real: format_prompt.py:224  →  {attr: str(value) for attr in cls._FIELD_ATTRIBUTES
#                                  if (value := getattr(info, attr, None)) is not None}
@exercise(expected={"x": 1, "z": 3})
def ex17_walrus_dict():
    src = {"x": 1, "z": 3}
    attrs = ["x", "y", "z"]
    return {k: v for k in attrs if (v := src.get(k)) is not None}


# 18. NESTED COMPREHENSION — flatten a list of lists -------------------------
# GOAL: flatten the matrix into one flat list [1,2,3,4,5].
# HINT: [ x for row in matrix for x in row ]  — outer loop first, then inner.
# real: capabilities/_ordering.py:32  →  [{type(leaf) for leaf in leaves} for leaves in cap_leaves]
@exercise(expected=[1, 2, 3, 4, 5])
def ex18_flatten():
    matrix = [[1, 2], [3, 4], [5]]
    return [x for rows in matrix for x in rows]


# 19. TERNARY INSIDE A COMPREHENSION — label each item -----------------------
# GOAL: label each number "even" or "odd".  [1,2,3,4] -> ["odd","even","odd","even"]
# HINT: the conditional goes BEFORE the for:  [ (<a> if <cond> else <b>) for n in nums ]
# real: toolsets/function.py:612  →  x if x is not None else fallback
@exercise(expected=["odd", "even", "odd", "even"])
def ex19_ternary():
    nums = [1, 2, 3, 4]
    return [("odd" if x % 2 else "even") for x in nums]


# 20. enumerate() IN A COMPREHENSION — index + value -------------------------
# GOAL: keep the values that sit at an EVEN index. ["a","b","c","d","e"] -> ["a","c","e"]
# HINT: [ v for i, v in enumerate(items) if <i is even?> ]
# real: _agent_graph.py:1904  →  for index, call in enumerate(tool_calls)
@exercise(expected=["a", "c", "e"])
def ex20_enumerate():
    items = ["a", "b", "c", "d", "e"]
    return [v for i, v in enumerate(items) if i % 2 == 0]


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 01 — Comprehensions\n  " + "─" * 48)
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
    print(f"  {passed} passed · {todo} todo · {failed} failed  "
          f"(of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
