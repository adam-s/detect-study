#!/usr/bin/env python3
"""
WORKSHEET 04a — Python Async & Generators  (yield · async/await · async generators)
==================================================================================

The machinery behind the agent: pydantic-ai streams model output through async
generators and manages resources with async context managers. This worksheet drills
exactly those, with citations into our exemplar:
    docs/pydantic/ADVANCED_PYTHON_PATTERNS.md  — §16 async generators, §15 async
    context managers, §7 asyncio.gather  (cited per-exercise as "see ADVANCED §n")

Twin of 04b_typescript_async_generators.ts — same concepts, same order, same answers.

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
Read the GOAL and HINT, then write it from memory.

Some exercises are `async def` — the harness runs them on an event loop for you.
An unfilled  ____  raises NameError, caught and shown as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/04a_python_async_generators.py
    # or:  uv run worksheets/04a_python_async_generators.py

Re-run after each blank. Goal: a green board (exit code 0). Pure standard library.
"""
import asyncio
import inspect
import itertools
from contextlib import asynccontextmanager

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
#  GENERATORS (sync)                                                          #
# =========================================================================== #

# 1. BASIC GENERATOR — yield produces a lazy stream --------------------------
# GOAL: list(gen()) is [1, 2, 3].
# HINT:  2
@exercise(expected=[1, 2, 3])
def ex01_basic_generator():
    def gen():
        yield 1
        yield 2
        yield 3
    return list(gen())


# 2. GENERATOR over a LOOP ----------------------------------------------------
# GOAL: the squares 0,1,4,9.
# HINT:  i * i
@exercise(expected=[0, 1, 4, 9])
def ex02_generator_loop():
    def squares(n):
        for i in range(n):
            yield i**2
    return list(squares(4))


# 3. LAZY — an infinite generator, but you only take 3 -----------------------
# GOAL: the first three naturals → [0, 1, 2].  (the generator never finishes;
#       islice stops pulling from it)
# HINT:  3
@exercise(expected=[0, 1, 2])
def ex03_lazy_take():
    def naturals():
        i = 0
        while True:
            yield i
            i += 1
    return list(itertools.islice(naturals(), 3))


# 4. yield from — delegate to another generator ------------------------------
# GOAL: [1, 2, 3, 4]  (ab() yields 1,2; then 3,4).
# HINT:  ab()
@exercise(expected=[1, 2, 3, 4])
def ex04_yield_from():
    def ab():
        yield 1
        yield 2

    def chained():
        yield from ab()
        yield 3
        yield 4
    return list(chained())


# 5. GENERATOR EXPRESSION feeding a builtin (no temp list) -------------------
# GOAL: sum of the squares of [1,2,3] → 14.
# HINT:  x * x for x in nums      (see ADVANCED/ BASIC §1 — genexpr into sum)
@exercise(expected=14)
def ex05_genexpr():
    nums = [1, 2, 3]
    return sum(x * x for x in nums)


# =========================================================================== #
#  ASYNC / AWAIT                                                              #
# =========================================================================== #

# 6. BASIC async/await --------------------------------------------------------
# GOAL: await the coroutine → 42.
# HINT:  42
@exercise(expected=42)
async def ex06_async_await():
    async def answer():
        return 42
    return await answer()


# 7. await a real coroutine (asyncio.sleep) ----------------------------------
# GOAL: after the (zero-second) sleep, return "done".
# HINT:  "done"
@exercise(expected="done")
async def ex07_await_sleep():
    async def work():
        await asyncio.sleep(0)
        return "done"
    return await work()


# 8. asyncio.gather — run coroutines CONCURRENTLY, results in order ----------
# GOAL: [1, 4, 9].
# HINT:  square(1), square(2), square(3)
@exercise(expected=[1, 4, 9])
async def ex08_gather():
    async def square(x):
        await asyncio.sleep(0)
        return x * x
    return await asyncio.gather(square(1), square(2), square(3))


# 9. gather(*tasks) — spread a list of coroutines (the pydantic-ai idiom) -----
# GOAL: [0, 1, 4, 9].
# HINT:  *tasks            (see ADVANCED §7 — await asyncio.gather(*tasks, ...))
@exercise(expected=[0, 1, 4, 9])
async def ex09_gather_spread():
    async def square(x):
        return x * x
    tasks = [square(i) for i in range(4)]
    return await asyncio.gather(*tasks)


# 10. SEQUENTIAL awaits — await inside a loop (one at a time) -----------------
# GOAL: total of awaited values → 6.
# HINT:  fetch(n)
@exercise(expected=6)
async def ex10_sequential():
    async def fetch(x):
        await asyncio.sleep(0)
        return x
    total = 0
    for n in [1, 2, 3]:
        total += await fetch(n)
    return total


# 11. ASYNC ERROR HANDLING — try/except around await -------------------------
# GOAL: catching the error returns "caught".
# HINT:  "caught"
@exercise(expected="caught")
async def ex11_async_error():
    async def boom():
        raise ValueError("nope")
    try:
        await boom()
    except ValueError:
        return "caught"
    return "no error"


# 12. asyncio.wait_for — bound a slow coroutine with a timeout ----------------
# GOAL: the 1s task can't finish in 0.01s, so we hit "timeout".
# HINT:  0.01
@exercise(expected="timeout")
async def ex12_timeout():
    async def slow():
        await asyncio.sleep(1)
        return "finished"
    try:
        return await asyncio.wait_for(slow(), timeout=0.1)
    except asyncio.TimeoutError:
        return "timeout"


# =========================================================================== #
#  ASYNC GENERATORS  (the streaming core — see ADVANCED §16)                  #
# =========================================================================== #

# 13. ASYNC GENERATOR — `async def` + yield, consumed with `async for` -------
# GOAL: [1, 2, 3].
# HINT:  2
@exercise(expected=[1, 2, 3])
async def ex13_async_gen():
    async def stream():
        yield 1
        yield 2
        yield 3
    out = []
    async for x in stream():
        out.append(x)
    return out


# 14. ASYNC GENERATOR over a loop, awaiting between yields --------------------
# GOAL: [0, 10, 20].
# HINT:  stream(3)
@exercise(expected=[0, 10, 20])
async def ex14_async_gen_loop():
    async def stream(n):
        for i in range(n):
            await asyncio.sleep(0)
            yield i * 10
    out = []
    async for x in stream(3):
        out.append(x)
    return out


# 15. STREAMING — accumulate deltas as they arrive ---------------------------
# GOAL: glue the pieces into "hello world".  (this is the agent's SSE pattern —
#       see ADVANCED §16, result.py _stream_text_deltas)
# HINT:  piece
@exercise(expected="hello world")
async def ex15_stream_accumulate():
    async def deltas():
        for piece in ["hello", " ", "world"]:
            yield piece
    acc = ""
    async for piece in deltas():
        acc += piece
    return acc


# 16. ASYNC COMPREHENSION — collect an async stream into a list --------------
# GOAL: [0, 1, 2, 3].
# HINT:  stream(4)
@exercise(expected=[0, 1, 2, 3])
async def ex16_async_comprehension():
    async def stream(n):
        for i in range(n):
            yield i
    return [x async for x in stream(4)]


# =========================================================================== #
#  RESOURCES & RESILIENCE                                                     #
# =========================================================================== #

# 17. @asynccontextmanager — setup / yield / teardown (see ADVANCED §15) ------
# GOAL: the log records enter → body → exit in order.
# HINT:  "exit"        (the teardown after the yield, run when the `async with` exits)
@exercise(expected=["enter", "body", "exit"])
async def ex17_async_context_manager():
    log = []

    @asynccontextmanager
    async def scope():
        log.append("enter")
        yield
        log.append("exit")

    async with scope():
        log.append("body")
    return log


# 18. gather(return_exceptions=True) — collect results even if some fail ------
# GOAL: ["ok", "boom"] — the failure comes back as a value, not a raise.
# HINT:  True          (see ADVANCED §7 — gather(*tasks, return_exceptions=True))
@exercise(expected=["ok", "boom"])
async def ex18_gather_exceptions():
    async def good():
        return "ok"

    async def bad():
        raise ValueError("boom")
    results = await asyncio.gather(good(), bad(), return_exceptions=True)
    return [r if isinstance(r, str) else str(r) for r in results]


# 19. BREAK out of an infinite async stream early ----------------------------
# GOAL: take values until x reaches 3 → [0, 1, 2].
# HINT:  3
@exercise(expected=[0, 1, 2])
async def ex19_async_gen_break():
    async def naturals():
        i = 0
        while True:
            yield i
            i += 1
    out = []
    async for x in naturals():
        if x >= 3:
            break
        out.append(x)
    return out


# 20. GENERATOR CLEANUP — finally runs on close() ----------------------------
# GOAL: ["a","b","cleanup"] — closing the generator triggers its finally.
# HINT:  "cleanup"     (resource cleanup — BASIC §5 / ADVANCED §15 finally)
@exercise(expected=["a", "b", "cleanup"])
def ex20_generator_finally():
    log = []

    def gen():
        try:
            yield "a"
            yield "b"
        finally:
            log.append("cleanup")
    g = gen()
    log.append(next(g))
    log.append(next(g))
    g.close()  # triggers the finally
    return log


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 04a — Python Async & Generators\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
            if inspect.iscoroutine(got):
                got = asyncio.run(got)  # drive the async exercises
        except NameError as e:
            if "____" in str(e):
                todo += 1
                print(f"  …  {name:<28} TODO  (still a ____ to fill)")
                continue
            failed += 1
            print(f"  ✗  {name:<28} FAIL  ({e})")
            continue
        except Exception as e:  # noqa: BLE001 — worksheet wants any error surfaced
            failed += 1
            print(f"  ✗  {name:<28} FAIL  ({type(e).__name__}: {e})")
            continue
        if got == expected:
            passed += 1
            print(f"  ✓  {name:<28} PASS")
        else:
            failed += 1
            print(f"  ✗  {name:<28} FAIL  got {got!r}, want {expected!r}")
    print("  " + "─" * 48)
    print(f"  {passed} passed · {todo} todo · {failed} failed  (of {len(EXERCISES)})\n")
    return 0 if (todo == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(_run())
