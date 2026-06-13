#!/usr/bin/env python3
"""
WORKSHEET 04d — asyncio  (tasks · concurrency · timeouts · synchronization)
==========================================================================

04a taught async/await and async generators. This one drills the asyncio MODULE
itself — the primitives you reach for when you need real concurrency: Tasks,
TaskGroups, timeouts, cancellation, Locks/Semaphores/Events/Queues, to_thread.

These are the tools behind rate-limiting API calls, bounding slow work with a
timeout, and fanning out concurrent requests — exactly what an agent backend does.

Uses Python 3.11 features (asyncio.TaskGroup, asyncio.timeout()).

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
Many exercises are `async def` — the harness drives them on an event loop for you.
An unfilled  ____  raises NameError, caught and shown as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/04d_asyncio.py
    # or:  uv run worksheets/04d_asyncio.py

Re-run after each blank. Goal: a green board (exit code 0). Pure standard library.
"""
import asyncio
import inspect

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
#  TASKS — schedule coroutines to run concurrently                            #
# =========================================================================== #

# 1. asyncio.run — the entry point that starts async from sync land ----------
# GOAL: run main() to completion → 7.  (NOTE: this exercise is a *sync* def — it
#       starts the event loop itself, the way a real program's `if __name__` does.)
# HINT:  asyncio.run(main())
@exercise(expected=7)
def ex01_asyncio_run():
    async def main():
        await asyncio.sleep(0)
        return 7
    return ____


# 2. create_task — schedule a coroutine, then await the Task -----------------
# GOAL: 10.  create_task starts it running; awaiting the task gets its result.
# HINT:  task
@exercise(expected=10)
async def ex02_create_task():
    async def work():
        await asyncio.sleep(0)
        return 10
    task = asyncio.create_task(work())
    return await ____


# 3. CONCURRENCY — two tasks interleave at each await ------------------------
# GOAL: ["a-start","b-start","a-end","b-end"] — both start before either ends,
#       because each yields control at `await asyncio.sleep(0)`.
# HINT:  b
@exercise(expected=["a-start", "b-start", "a-end", "b-end"])
async def ex03_concurrent():
    log = []

    async def step(name):
        log.append(f"{name}-start")
        await asyncio.sleep(0)  # hand control back to the loop here
        log.append(f"{name}-end")
    a = asyncio.create_task(step("a"))
    b = asyncio.create_task(step("b"))
    await asyncio.gather(a, ____)
    return log


# 4. gather preserves SUBMISSION order (not finish order) --------------------
# GOAL: [1, 2, 3] — task 1 sleeps longest but still comes back first.
# HINT:  3
@exercise(expected=[1, 2, 3])
async def ex04_gather_order():
    async def after(delay, val):
        await asyncio.sleep(delay)
        return val
    return await asyncio.gather(after(0.03, 1), after(0.01, 2), after(0.02, ____))


# 5. as_completed — process results in FINISH order --------------------------
# GOAL: [2, 3, 1] — fastest first (0.01, then 0.02, then 0.03).
# HINT:  coro
@exercise(expected=[2, 3, 1])
async def ex05_as_completed():
    async def after(delay, val):
        await asyncio.sleep(delay)
        return val
    tasks = [after(0.03, 1), after(0.01, 2), after(0.02, 3)]
    out = []
    for coro in asyncio.as_completed(tasks):
        out.append(await ____)
    return out


# 6. TaskGroup — structured concurrency (3.11): all tasks awaited at block exit
# GOAL: [1, 4, 9].
# HINT:  [1, 2, 3]
@exercise(expected=[1, 4, 9])
async def ex06_task_group():
    async def square(x):
        await asyncio.sleep(0)
        return x * x
    nums = ____
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(square(i)) for i in nums]
    return [t.result() for t in tasks]  # all done once the `async with` exits


# =========================================================================== #
#  TIMEOUTS & CANCELLATION                                                    #
# =========================================================================== #

# 7. asyncio.timeout() — cancel a too-slow block (3.11) ----------------------
# GOAL: the 1s body can't finish in 0.01s → "timeout".
# HINT:  0.01
@exercise(expected="timeout")
async def ex07_timeout():
    try:
        async with asyncio.timeout(____):
            await asyncio.sleep(1)
        return "finished"
    except TimeoutError:
        return "timeout"


# 8. timeout() success path — finishes in time -------------------------------
# GOAL: completes within the 1s budget → "ok".
# HINT:  quick()
@exercise(expected="ok")
async def ex08_timeout_ok():
    async def quick():
        await asyncio.sleep(0)
        return "ok"
    async with asyncio.timeout(1.0):
        return await ____


# 9. CANCELLATION — task.cancel() raises CancelledError into the task --------
# GOAL: cancelling the sleeping task surfaces as "cancelled".
# HINT:  task
@exercise(expected="cancelled")
async def ex09_cancel():
    async def forever():
        await asyncio.sleep(10)
    task = asyncio.create_task(forever())
    await asyncio.sleep(0)  # let it reach the sleep
    task.cancel()
    try:
        return await ____
    except asyncio.CancelledError:
        return "cancelled"


# 10. asyncio.wait(return_when=FIRST_COMPLETED) — react to whoever wins -------
# GOAL: "fast" — the 0.01s task beats the 1s one.
# HINT:  asyncio.FIRST_COMPLETED
@exercise(expected="fast")
async def ex10_wait_first():
    async def fast():
        await asyncio.sleep(0.01)
        return "fast"

    async def slow():
        await asyncio.sleep(1)
        return "slow"
    done, pending = await asyncio.wait(
        [asyncio.create_task(fast()), asyncio.create_task(slow())],
        return_when=____,
    )
    for t in pending:
        t.cancel()  # tidy up the loser
    return next(iter(done)).result()


# 11. gather propagates the FIRST exception (no return_exceptions) ------------
# GOAL: "boom" — bad() raises, and gather re-raises it.
# HINT:  e
@exercise(expected="boom")
async def ex11_gather_raises():
    async def good():
        return "ok"

    async def bad():
        raise ValueError("boom")
    try:
        await asyncio.gather(good(), bad())
        return "no error"
    except ValueError as e:
        return str(____)


# =========================================================================== #
#  SYNCHRONIZATION PRIMITIVES                                                 #
# =========================================================================== #

# 12. asyncio.Lock — only one coroutine in the critical section at a time ----
# GOAL: [1, 2, 3] — the lock serializes the appends in start order.
# HINT:  lock
@exercise(expected=[1, 2, 3])
async def ex12_lock():
    lock = asyncio.Lock()
    out = []

    async def critical(n):
        async with ____:
            out.append(n)
            await asyncio.sleep(0)  # still holding the lock across the await
    await asyncio.gather(critical(1), critical(2), critical(3))
    return out


# 13. asyncio.Semaphore — cap how many run at once (rate limiting) -----------
# GOAL: peak concurrency never exceeds 2, even with 5 tasks → 2.
# HINT:  2
@exercise(expected=2)
async def ex13_semaphore():
    sem = asyncio.Semaphore(____)
    active = peak = 0

    async def task():
        nonlocal active, peak
        async with sem:
            active += 1
            peak = max(peak, active)
            await asyncio.sleep(0.01)
            active -= 1
    await asyncio.gather(*[task() for _ in range(5)])
    return peak


# 14. asyncio.Event — one coroutine waits until another signals --------------
# GOAL: the waiter unblocks only after set() → "go".
# HINT:  event       (the object the waiter blocks on)
@exercise(expected="go")
async def ex14_event():
    event = asyncio.Event()
    result = []

    async def waiter():
        await ____.wait()  # blocks here until the event is set
        result.append("go")

    async def setter():
        await asyncio.sleep(0.01)
        event.set()  # releases the waiter
    await asyncio.gather(waiter(), setter())
    return result[0]


# 15. asyncio.Queue — producer/consumer hand-off -----------------------------
# GOAL: the consumer drains [0,1,2,3] (None is the stop sentinel).
# HINT:  queue.get()
@exercise(expected=[0, 1, 2, 3])
async def ex15_queue():
    queue = asyncio.Queue()

    async def producer():
        for i in range(4):
            await queue.put(i)
        await queue.put(None)
    out = []

    async def consumer():
        while True:
            item = await ____
            if item is None:
                break
            out.append(item)
    await asyncio.gather(producer(), consumer())
    return out


# =========================================================================== #
#  BRIDGING & A CAPSTONE                                                      #
# =========================================================================== #

# 16. asyncio.to_thread — run BLOCKING code without freezing the loop --------
# GOAL: 42 — a normal blocking function, offloaded to a worker thread.
# HINT:  blocking
@exercise(expected=42)
async def ex16_to_thread():
    def blocking():  # synchronous, would block the loop if called directly
        return 6 * 7
    return await asyncio.to_thread(____)


# 17. await a LIST of tasks (manual gather) ----------------------------------
# GOAL: sum of the awaited results → 6.
# HINT:  tasks
@exercise(expected=6)
async def ex17_task_list():
    async def fetch(x):
        await asyncio.sleep(0)
        return x
    tasks = [asyncio.create_task(fetch(i)) for i in [1, 2, 3]]
    results = [await t for t in ____]
    return sum(results)


# 18. CAPSTONE — bounded concurrent map (Semaphore + gather + map) -----------
# GOAL: [0, 2, 4, 6] — double each, but never more than 2 in flight.
#       (this is THE pattern for rate-limited concurrent API/LLM calls)
# HINT:  range(4)
@exercise(expected=[0, 2, 4, 6])
async def ex18_bounded_map():
    sem = asyncio.Semaphore(2)

    async def double(x):
        async with sem:
            await asyncio.sleep(0)
            return x * 2
    return await asyncio.gather(*[double(i) for i in ____])


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 04d — asyncio\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
            if inspect.iscoroutine(got):
                got = asyncio.run(got)  # drive the async exercises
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
