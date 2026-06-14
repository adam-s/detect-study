#!/usr/bin/env python3
"""
WORKSHEET 10a — Python Data Wrangling  (json · Counter · text · slicing · itertools)
===================================================================================

Reverse-engineered from a REAL pipeline file in this repo:
    sound-diagnostics/pipeline/fusion.py
Every exercise drills a technique that file actually uses, and cites the line so you
can read the grown-up version after writing the toy one. These are the everyday data
moves — parse JSON, tally with Counter, slice text, batch, flatten — that show up in
practically every take-home and many live rounds.

This is the TWIN of 10b_typescript_data_wrangling.ts — same 20 exercises, same order,
same expected answers. Do one, then the other, and watch where Python and TS diverge
(Counter vs hand-rolled freq, json.dumps' spaces, `"sep".join` vs `arr.join`, etc.).

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/10a_python_data_wrangling.py
    # or:  uv run worksheets/10a_python_data_wrangling.py

Re-run after each blank. Goal: a green board (exit code 0). Standard library only.
"""
import json
from collections import Counter
from itertools import accumulate, chain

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
#  JSON — parse, dump, round-trip, JSONL                                       #
# =========================================================================== #

# 1. json.loads — string -> dict, then read a field --------------------------
# GOAL: pull the cause out of a JSON string -> "cv joint".
# HINT:  "cause"        (fusion.py:85,91 — json.loads(...) then index by key)
@exercise(expected="cv joint")
def ex01_json_parse():
    s = '{"cause": "cv joint", "confidence": 0.8}'
    return json.loads(s)["cause"]


# 2. json.dumps -> json.loads — a round-trip returns an equal object ---------
# GOAL: dumping then loading gives back the same dict -> True.
# HINT:  json.dumps(obj)   (fusion.py:81 — json.dumps; :91/98 — json.loads)
@exercise(expected=True)
def ex02_json_roundtrip():
    obj = {"cause": "cv joint", "confidence": 0.8}
    restored = json.loads(json.dumps(obj))
    return restored == obj


# 3. JSONL — one JSON object per line; parse each, then aggregate ------------
# GOAL: total the confidences across two records -> 1.2.
# HINT:  "confidence"   (fusion.py:91 — [json.loads(l) for l in open(path)])
@exercise(expected=1.2)
def ex03_jsonl_sum():
    lines = ['{"confidence": 0.5}', '{"confidence": 0.7}']
    recs = [json.loads(l) for l in lines]
    return round(sum(r["confidence"] for r in recs), 1)

# =========================================================================== #
#  DICT .get — safe reads with fallbacks                                       #
# =========================================================================== #

# 4. .get(key, default) — read a key that might be missing -------------------
# GOAL: a missing key returns the fallback "?" instead of crashing.
# HINT:  "?"            (fusion.py:64 — c.get('pulse_hz','?'))
@exercise(expected="?")
def ex04_get_default():
    r = {"l1": "growl"}
    return r.get("missing", "?")

# 5. `.get(k) or {}` — turn a None/missing value into a safe empty dict ------
# GOAL: cyclic is None, so fall back to {} and the nested get -> "none".
# HINT:  {}             (fusion.py:63 — c = r.get("cyclic") or {})
@exercise(expected="none")
def ex05_get_or_empty():
    r = {"cyclic": None}
    c = r.get("cyclic") or {}
    return c.get("pulse_hz", "none")


# =========================================================================== #
#  COUNTER — tally, rank, flatten-and-count                                    #
# =========================================================================== #

# 6. Counter -> dict — tally how often each value appears --------------------
# GOAL: {"fault":3, "normal":1, "nonauto":1}.
# HINT:  kinds          (fusion.py:144 — dict(Counter(r.get('fused_kind') ...)))
@exercise(expected={"fault": 3, "normal": 1, "nonauto": 1})
def ex06_counter_dict():
    kinds = ["fault", "fault", "normal", "nonauto", "fault"]
    return dict(Counter(kinds))


# 7. most_common(n) — the top entries, as (value, count) pairs ---------------
# GOAL: the single most frequent cause -> ("cv joint", 3).
# HINT:  1              (fusion.py:145 — .most_common(15))
@exercise(expected=("cv joint", 3))
def ex07_most_common():
    causes = ["cv joint", "wheel bearing", "cv joint", "cv joint", "wheel bearing"]
    return Counter(causes).most_common(1)[0]


# 8. FLATTEN-AND-COUNT — a double-for generator melts lists-of-lists ---------
# GOAL: tally every support tag across records -> {"audio":2, "overlay":1}.
# HINT:  s              (fusion.py:146 — Counter(s for r in recs for s in (...)))
@exercise(expected={"audio": 2, "overlay": 1})
def ex08_flatten_count():
    recs = [{"support": ["audio", "overlay"]}, {"support": ["audio"]}, {"support": []}]
    return dict(Counter(s for r in recs for s in r["support"]))


# =========================================================================== #
#  TEXT — slice, extract, replace, join, split, format                         #
# =========================================================================== #

# 9. TRUNCATE — keep the first N characters ----------------------------------
# GOAL: first 4 chars of "abcdefghij" -> "abcd".
# HINT:  4              (fusion.py:70,73 — v[:200], tc[0][:160])
@exercise(expected="abcd")
def ex09_truncate():
    s = "abcdefghij"
    return s[:4]


# 10. EXTRACT — carve out the [...] substring (find first '[' to last ']') ---
# GOAL: "noise [1,2,3] trailing" -> "[1,2,3]".
# HINT:  end + 1        (fusion.py:85 — out[out.index("["):out.rindex("]")+1])
@exercise(expected="[1,2,3]")
def ex10_extract_substring():
    out = "noise [1,2,3] trailing"
    start = out.index("[")       # first '['
    end = out.rindex("]")        # LAST ']'
    return out[start:end + 1]       # +1 because a slice's stop is exclusive


# 11. replace — swap a filename suffix ---------------------------------------
# GOAL: "data/corpus.jsonl" -> "data/corpus.fused.jsonl".
# HINT:  ".fused.jsonl"  (fusion.py:139 — path.replace(".jsonl", ".fused.jsonl"))
@exercise(expected="data/corpus.fused.jsonl")
def ex11_replace():
    path = "data/corpus.jsonl"
    return path.replace(".jsonl", ".fused.jsonl")


# 12. join — glue a list into one string with a separator -------------------
# GOAL: ["a","b","c"] -> "a\nb\nc".
# HINT:  "\n"           (fusion.py:140 — "\n".join(json.dumps(r) for r in recs))
@exercise(expected="a\nb\nc")
def ex12_join():
    rows = ["a", "b", "c"]
    return "\n".join(rows)


# 13. split — break a string into a list --------------------------------------
# GOAL: "a,b,c,d" -> 4 pieces.
# HINT:  ","
@exercise(expected=4)
def ex13_split():
    blob = "a,b,c,d"
    return len(blob.split(","))


# 14. FORMAT SPEC — fixed-point with 0 decimals ------------------------------
# GOAL: 2 of 8 as a whole-number percent -> "25".  (format(x, spec) == f"{x:spec}")
# HINT:  ".0f"          (fusion.py:143 — f"{100*nh/len(recs):.0f}%")
@exercise(expected="25")
def ex14_format_spec():
    nh, total = 2, 8
    format(100 * nh / total, ".0f")
    return format(100 * nh / total, ".0f")


# =========================================================================== #
#  LISTS — batch, filter-by-field, key-by, type-guard                          #
# =========================================================================== #

# 15. CHUNK — slice a list into fixed-size batches ---------------------------
# GOAL: [1,2,3,4,5] in batches of 2 -> [[1,2],[3,4],[5]].
# HINT:  n              (fusion.py:105 — [pending[k:k+BATCH] for k in range(0,len,BATCH)])
@exercise(expected=[[1, 2], [3, 4], [5]])
def ex15_chunk():
    items = [1, 2, 3, 4, 5]
    n = 2
    return [items[k:k + n] for k in range(0, len(items), n)]


# 16. FILTER BY FIELD — keep records where a flag is falsy -------------------
# GOAL: ids of records not yet done -> ["b", "c"].
# HINT:  "done"         (fusion.py:104 — [... for i in range(...) if recs[i][...] not in cache])
@exercise(expected=["b", "c"])
def ex16_filter_field():
    recs = [{"id": "a", "done": True}, {"id": "b", "done": False}, {"id": "c", "done": False}]
    return [r["id"] for r in recs if not r["done"]]


# 17. KEY-BY — build a lookup dict keyed by one field ------------------------
# GOAL: index results by their "i" field, then read i=1's value -> "b".
# HINT:  "i"            (fusion.py:85 — {o["i"]: o for o in json.loads(...)})
@exercise(expected="b")
def ex17_key_by():
    results = [{"i": 0, "v": "a"}, {"i": 1, "v": "b"}]
    by_i = {o["i"]: o for o in results}
    return by_i[1]["v"]


# 18. isinstance — guard before a string-only operation ----------------------
# GOAL: slice only when it's a string -> "hel".
# HINT:  str            (fusion.py:70 — v[:200] if isinstance(v, str) else v)
@exercise(expected="hel")
def ex18_isinstance():
    v = "hello"
    return v[:3] if isinstance(v, str) else v


# =========================================================================== #
#  ITERTOOLS — chain (flatten), accumulate (running totals)                    #
# =========================================================================== #

# 19. chain.from_iterable — flatten a list of lists --------------------------
# GOAL: [[1,2],[3],[4,5]] -> [1,2,3,4,5].
# HINT:  groups         (chain.from_iterable(groups) lazily concatenates them)
@exercise(expected=[1, 2, 3, 4, 5])
def ex19_chain():
    groups = [[1, 2], [3], [4, 5]]
    return list(chain.from_iterable(groups))


# 20. accumulate — running totals --------------------------------------------
# GOAL: [1,2,3,4] -> [1,3,6,10]  (each is the sum so far).
# HINT:  [1, 2, 3, 4]
@exercise(expected=[1, 3, 6, 10])
def ex20_accumulate():
    return list(accumulate([1,2,3,4]))


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 10a — Python Data Wrangling\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
        except NameError as e:
            if "____" in str(e):
                todo += 1
                print(f"  …  {name:<30} TODO  (still a ____ to fill)")
                continue
            failed += 1
            print(f"  ✗  {name:<30} FAIL  ({e})")
            continue
        except Exception as e:  # noqa: BLE001 — worksheet wants any error surfaced
            failed += 1
            print(f"  ✗  {name:<30} FAIL  ({type(e).__name__}: {e})")
            continue
        if got == expected:
            passed += 1
            print(f"  ✓  {name:<30} PASS")
        else:
            failed += 1
            print(f"  ✗  {name:<30} FAIL  got {got!r}, want {expected!r}")
    print("  " + "─" * 48)
    print(f"  {passed} passed · {todo} todo · {failed} failed  (of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
