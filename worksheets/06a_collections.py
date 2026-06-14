#!/usr/bin/env python3
"""
WORKSHEET 06a — Collections & Lookups  (dict · set · Counter · defaultdict · sorting)
====================================================================================

The data-structure muscle memory behind ~80% of easy/medium interview problems:
"have I seen this?", "how many of each?", "group these", "look this up fast".

This is the TWIN of 06b_collections.ts — same 18 exercises, same order, same expected
answers. Do the TS one FIRST (your stronger language), then rebuild the SAME idea here.
The shape stays the same; only the words change:

    new Map()   ->  {}  / dict()        map.get(k)        ->  d[k]
    new Set()   ->  set()               map.has(k)        ->  k in d
    obj counting->  collections.Counter arr.sort(cmp)     ->  sorted(key=, reverse=)

The Python-specific superpowers worth recalling (TS has no direct equivalent):
    Counter(iterable)            -> {item: count} in one line
    collections.defaultdict(list)-> auto-creates the empty bucket on first touch
    d.get(k, default)            -> read with a fallback, no KeyError

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/06a_collections.py
    # or:  uv run worksheets/06a_collections.py

Re-run after each blank. Goal: a green board (exit code 0). Standard library only.
"""
from collections import Counter, defaultdict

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
#  SET — membership & dedup  ("have I seen this?")                            #
# =========================================================================== #

# 1. BUILD a set from a list (deduplicates) ----------------------------------
# GOAL: the set of [1,1,2,3,3] has 3 elements.
# HINT:  set(nums)            (new Set(nums) -> set(nums))
@exercise(expected=3)
def ex01_set_from_array():
    nums = [1, 1, 2, 3, 3]
    s = set(nums)
    return len(s)


# 2. MEMBERSHIP — is x in the set? -------------------------------------------
# GOAL: 2 is present → True.
# HINT:  2 in s              (s.has(2) -> 2 in s)
@exercise(expected=True)
def ex02_set_has():
    s = {1, 2, 3}
    return 2 in s


# 3. DEDUP a list via set, back to a sorted list -----------------------------
# GOAL: [1,1,2,3,3] -> [1,2,3].
# HINT:  sorted(set(nums))   ([...new Set(x)] -> sorted(set(x)) to fix order)
@exercise(expected=[1, 2, 3])
def ex03_dedup():
    nums = [1, 1, 2, 3, 3]
    return sorted(set(nums))


# 4. FIRST DUPLICATE — the seen-set pattern ----------------------------------
# GOAL: first value that repeats in [2,4,3,4,2] is 4.
# HINT:  n in seen
@exercise(expected=4)
def ex04_first_dup():
    nums = [2, 4, 3, 4, 2]
    seen = set()
    for n in nums:
        if n in seen:
            return n
        seen.add(n)
    return -1


# =========================================================================== #
#  DICT — key -> something  ("look this up")                                  #
# =========================================================================== #

# 5. SET then GET ------------------------------------------------------------
# GOAL: store "a"->1, read it back -> 1.
# HINT:  d["a"]              (m.get("a") -> d["a"])
@exercise(expected=1)
def ex05_dict_get():
    d = {}
    d["a"] = 1
    return d.get("a")


# 6. GET-WITH-DEFAULT — count occurrences ------------------------------------
# GOAL: count letters of "aab"; return the count of "a" -> 2.
# HINT:  d.get(c, 0) + 1     (the missing-key fallback; like (m.get(c) ?? 0)+1)
@exercise(expected=2)
def ex06_count_default():
    d = {}
    for c in "aab":
        d[c] = d.get(c, 0) + 1
    return d["a"]


# 7. CONTAINS — guard before you use a key -----------------------------------
# GOAL: "x" is NOT in the dict -> False.
# HINT:  "x" in d            (m.has("x") -> "x" in d)
@exercise(expected=False)
def ex07_dict_has():
    d = {"a": 1}
    return "x" in d


# =========================================================================== #
#  COUNTING & FREQUENCY  (Counter — Python's one-liner superpower)            #
# =========================================================================== #

# 8. Counter — frequency map in ONE call -------------------------------------
# GOAL: "mississippi" has 4 of "s".
# HINT:  Counter(s)          (replaces the whole manual freq loop)
@exercise(expected=4)
def ex08_counter():
    s = "mississippi"
    freq = Counter(s)
    return freq["s"]


# 9. MOST COMMON — Counter hands you the ranking -----------------------------
# GOAL: most frequent char in "aabbbc" is "b".
# HINT:  freq.most_common(1)[0][0]   (most_common(n) -> [(key, count), ...])
@exercise(expected="b")
def ex09_most_common():
    freq = Counter("aabbbc")
    return freq.most_common(1)[0][0]


# 10. ANAGRAM CHECK — same letters, any order --------------------------------
# GOAL: "listen" and "silent" are anagrams -> True.
# HINT:  Counter(s)          (two strings are anagrams iff their Counters match)
@exercise(expected=True)
def ex10_anagram():
    def norm(s):
        return Counter(s)
    return norm("listen") == norm("silent")


# =========================================================================== #
#  GROUPING  (defaultdict — no "if key missing" boilerplate)                  #
# =========================================================================== #

# 11. GROUP BY — split numbers into even/odd buckets -------------------------
# GOAL: {"even":[2,4], "odd":[1,3]}; return the even bucket.
# HINT:  "even" if n % 2 == 0 else "odd"
@exercise(expected=[2, 4])
def ex11_group_by():
    nums = [1, 2, 3, 4]
    groups = defaultdict(list)   
    for n in nums:
        key = 'even' if n % 2 == 0 else 'odd'
        groups[key].append(n)       # no "if key not in groups" needed
    return groups["even"]


# 12. GROUP ANAGRAMS — key = sorted letters ----------------------------------
# GOAL: ["eat","tea","tan"] -> two groups; return how many groups.
# HINT:  "".join(sorted(w))   (canonical key: the word's letters, sorted)
@exercise(expected=2)
def ex12_group_anagrams():
    words = ["eat", "tea", "tan"]
    groups = defaultdict(list)
    for w in words:
        key = "".join(sorted(w))
        groups[key].append(w)
    return len(groups)


# =========================================================================== #
#  SORTING  (key= and reverse= — the part everyone forgets under pressure)    #
# =========================================================================== #

# 13. SORT NUMBERS — Python sorts numerically by default ---------------------
# GOAL: [10,2,1] -> [1,2,10].  (Unlike JS, no comparator needed!)
# HINT:  sorted(nums)        (the TS gotcha doesn't exist here)
@exercise(expected=[1, 2, 10])
def ex13_sort_numbers():
    nums = [10, 2, 1]
    return sorted(nums)


# 14. SORT DESCENDING --------------------------------------------------------
# GOAL: [1,3,2] -> [3,2,1].
# HINT:  reverse=True        (sorted(nums, reverse=True))
@exercise(expected=[3, 2, 1])
def ex14_sort_desc():
    nums = [1, 3, 2]
    return sorted(nums, reverse=True)


# 15. SORT BY KEY — order words by length ------------------------------------
# GOAL: ["ccc","a","bb"] -> ["a","bb","ccc"].
# HINT:  key=len            (sorted(words, key=len); like (a,b)=>a.length-b.length)
@exercise(expected=["a", "bb", "ccc"])
def ex15_sort_by_len():
    words = ["ccc", "a", "bb"]
    return sorted(words, key=len)


# 16. TOP-K — the k largest, descending --------------------------------------
# GOAL: top 2 of [5,1,4,2,3] -> [5,4].
# HINT:  sorted(nums, reverse=True)[:k]   (sort desc, then slice the first k)
@exercise(expected=[5, 4])
def ex16_top_k():
    nums = [5, 1, 4, 2, 3]
    k = 2
    return sorted(nums, reverse=True)[:k]


# =========================================================================== #
#  DICT <-> LIST  (items / comprehensions)                                    #
# =========================================================================== #

# 17. DICT VALUES — iterate the values ---------------------------------------
# GOAL: sum the values of {"a":1,"b":2,"c":3} -> 6.
# HINT:  d.values()         (Object.values(obj) -> d.values())
@exercise(expected=6)
def ex17_dict_values():
    d = {"a": 1, "b": 2, "c": 3}
    return sum(d.values())


# 18. INVERT a dict — swap keys and values -----------------------------------
# GOAL: {"a":1,"b":2} inverted, look up 2 -> "b".
# HINT:  v: k               (dict comprehension flips each pair: {v: k for ...})
@exercise(expected="b")
def ex18_invert():
    d = {"a": 1, "b": 2}
    inverted = {v:k for k, v in d.items()}
    return inverted[2]


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 06a — Collections & Lookups\n  " + "─" * 48)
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
