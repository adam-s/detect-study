#!/usr/bin/env python3
"""
WORKSHEET 08a — Python Function Args & `with`  (*args · **kwargs · unpacking · context mgrs)
===========================================================================================

PYTHON-ONLY drill — these idioms are where Python stops looking like TypeScript:
  - *args / **kwargs          gather extra positional / keyword arguments
  - *seq / **dict at a CALL   "spread" a list or dict into a call
  - a, *rest = ...            unpacking assignment (the star grabs the leftovers)
  - {**a, **b} / [*a, *b]     merge dicts / lists
  - with ... :                context managers — guaranteed setup/teardown (like a
                              built-in try/finally), via __enter__/__exit__ or @contextmanager

There is no TS twin: TS spreads arrays/objects too, but `*args`-vs-`**kwargs`,
keyword-only params, and `with` are Python's own. So this one stands alone.

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/08a_python_args_with.py
    # or:  uv run worksheets/08a_python_args_with.py

Re-run after each blank. Goal: a green board (exit code 0). Standard library only.
"""
from contextlib import contextmanager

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
#  DEFAULTS & VARIADICS — *args, **kwargs                                      #
# =========================================================================== #

# 1. DEFAULT ARGUMENT — used when the caller omits it ------------------------
# GOAL: greet("Sam") with the default greeting -> "Hi, Sam!".
# HINT:  "Hi"           (the default value of the greeting parameter)
@exercise(expected="Hi, Sam!")
def ex01_default_arg():
    def greet(name, greeting="Hi"):
        return f"{greeting}, {name}!"
    return greet("Sam")


# 2. *args — gather extra POSITIONAL arguments into a tuple ------------------
# GOAL: total(1, 2, 3) -> 6.  (def total(*nums) collects them; you make the call.)
# HINT:  1, 2, 3        (just pass several positional args; *nums gathers them)
@exercise(expected=6)
def ex02_args():
    def total(*nums): 
        return sum(nums)
    return total(1,2,3)


# 3. **kwargs — gather extra KEYWORD arguments into a dict -------------------
# GOAL: collect(a=1, b=2)["a"] -> 1.  Inside collect, what holds the keywords?
# HINT:  kwargs         (keyword arguments arrive as an ordinary dict)
@exercise(expected=1)
def ex03_kwargs():
    def collect(**kwargs):
        return kwargs         # the dict {"a": 1, "b": 2}
    return collect(a=1, b=2)["a"]


# 4. SPREAD a list into POSITIONAL params (* at the call site) ---------------
# GOAL: add(*[1,2,3]) fills a, b, c -> 6.
# HINT:  *args          (the * unpacks the list into three positional slots)
@exercise(expected=6)
def ex04_spread_positional():
    def add(a, b, c):
        return a + b + c
    args = [1, 2, 3]
    return add(*args)


# 5. SPREAD a dict into KEYWORD params (** at the call site) -----------------
# GOAL: make(**{"host":"localhost","port":8080}) -> "localhost:8080".
# HINT:  **config       (the ** unpacks the dict into host=..., port=...)
@exercise(expected="localhost:8080")
def ex05_spread_keyword():
    def make(host, port):
        return f"{host}:{port}"
    config = {"host": "localhost", "port": 8080}
    return make(**config)


# 6. KEYWORD-ONLY — anything after a bare * MUST be named at the call --------
# GOAL: connect("db", secure=True) -> "db secure=True".
# HINT:  secure=True    (because of the *, you can't pass it positionally)
@exercise(expected="db secure=True")
def ex06_keyword_only():
    def connect(host, *, secure=False):
        return f"{host} secure={secure}"
    return connect("db", secure=True)


# =========================================================================== #
#  UNPACKING — the left-hand side of `=`                                       #
# =========================================================================== #

# 7. UNPACK — split a sequence into named variables --------------------------
# GOAL: a, b, c = [1,2,3]; return b -> 2.
# HINT:  point          (the list on the right-hand side)
@exercise(expected=2)
def ex07_unpack_assign():
    point = [1, 2, 3]
    a, b, c = point
    return b


# 8. STAR-UNPACK — one variable grabs "the rest" as a list ------------------
# GOAL: first, *rest = [1,2,3,4]; return the rest -> [2,3,4].
# HINT:  rest           (the *-variable soaks up everything after first)
@exercise(expected=[2, 3, 4])
def ex08_star_unpack():
    nums = [1, 2, 3, 4]
    first, *rest = nums
    return rest


# 9. STAR-IN-THE-MIDDLE — head, middle, tail --------------------------------
# GOAL: first, *middle, last = [1,2,3,4,5]; return middle -> [2,3,4].
# HINT:  middle
@exercise(expected=[2, 3, 4])
def ex09_star_middle():
    nums = [1, 2, 3, 4, 5]
    first, *middle, last = nums
    return middle


# 10. SWAP — exchange two values with no temp variable ----------------------
# GOAL: swap a=1, b=2 -> [2, 1].
# HINT:  b, a           (the right side is a tuple; Python builds it then unpacks)
@exercise(expected=[2, 1])
def ex10_swap():
    a, b = 1, 2
    a, b = b, a
    return [a, b]


# =========================================================================== #
#  MERGING — ** for dicts, * for lists                                         #
# =========================================================================== #

# 11. DICT MERGE — combine two dicts; the later one wins on conflicts --------
# GOAL: {"a":1,"b":2} merged with {"b":3} -> b is 3.
# HINT:  **defaults, **override   (spread both into one new dict)
@exercise(expected=3)
def ex11_dict_merge():
    defaults = {"a": 1, "b": 2}
    override = {"b": 3}
    merged = {**defaults, **override}
    return merged["b"]


# 12. LIST MERGE — flatten two lists into one -------------------------------
# GOAL: [1,2] + [3,4] via spread -> [1,2,3,4].
# HINT:  *a, *b
@exercise(expected=[1, 2, 3, 4])
def ex12_list_merge():
    a = [1, 2]
    b = [3, 4]
    return [*a, *b]


# 13. THE MUTABLE-DEFAULT TRAP — a famous Python gotcha ---------------------
# GOAL: two independent calls don't share state; append_to(2) alone -> [2].
# WHY:  a default like  target=[]  is created ONCE and reused across calls.
#       The fix is target=None, then make a fresh [] inside.
# HINT:  None           (NEVER use a mutable default value)
@exercise(expected=[2])
def ex13_mutable_default():
    def append_to(item, target=None):
        if target is None:
            target = []
        target.append(item)
        return target
    append_to(1)             # if the default were [], this would leak into...
    return append_to(2)      # ...this call. With None, each call is fresh -> [2].


# 14. MULTIPLE RETURN VALUES — functions return tuples ----------------------
# GOAL: minmax([3,1,4,1,5]) -> unpack to lo=1, hi=5; return [1, 5].
# HINT:  [lo, hi]
@exercise(expected=[1, 5])
def ex14_return_tuple():
    def minmax(nums):
        return min(nums), max(nums)   # a 2-tuple
    lo, hi = minmax([3, 1, 4, 1, 5])
    return [lo, hi]


# =========================================================================== #
#  CONTEXT MANAGERS — the `with` statement                                     #
# =========================================================================== #

# 15. __enter__ / __exit__ — guaranteed setup and teardown ------------------
# GOAL: using the resource logs ["open", "use", "close"] in order.
# HINT:  self           (__enter__ hands the resource to the `with` body)
@exercise(expected=["open", "use", "close"])
def ex15_with_protocol():
    class Resource:
        def __init__(self):
            self.log = []

        def __enter__(self):
            self.log.append("open")
            return ", ".join(self.log)          # whatever you return becomes the `as` value

        def __exit__(self, *exc):
            self.log.append("close")   # ALWAYS runs on the way out
    r = Resource()
    with r:
        r.log.append("use")
    return r.log


# 16. with ... as — bind what __enter__ returns -----------------------------
# GOAL: `with Box() as value` gives value == 42.
# HINT:  value          (the name after `as` holds __enter__'s return)
@exercise(expected=42)
def ex16_with_as():
    class Box:
        def __enter__(self):
            return 42
        def __exit__(self, *exc):
            return False
    with Box() as value:
        result = value
    return result


# 17. @contextmanager — write a context manager as a generator --------------
# GOAL: tag("b") wraps the body -> ["<b>", "hi", "</b>"].
# HINT:  yield          (code BEFORE yield is setup; AFTER yield is teardown)
@exercise(expected=["<b>", "hi", "</b>"])
def ex17_contextmanager():
    out = []

    @contextmanager
    def tag(name):
        out.append(f"<{name}>")
        yield                      # control jumps to the `with` body right here
        out.append(f"</{name}>")
    with tag("b"):
        out.append("hi")
    return out


# 18. TEARDOWN RUNS EVEN ON ERROR — and __exit__ can swallow it --------------
# GOAL: the block raises, yet cleanup still ran -> g.closed is True.
# WHY:  __exit__ runs no matter what; returning True suppresses the exception.
# HINT:  g.closed
@exercise(expected=True)
def ex18_with_on_error():
    class Guard:
        def __init__(self):
            self.closed = False

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.closed = True
            return True           # True => "I handled it", error does not propagate
    g = Guard()
    with g:
        raise ValueError("boom")  # would crash, but __exit__ swallows it
    return g.closed


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 08a — Python Function Args & `with`\n  " + "─" * 48)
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
