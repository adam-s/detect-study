/**
 * WORKSHEET 04b — TypeScript Async & Generators  (yield · async/await · async generators)
 * =======================================================================================
 *
 * The machinery behind the side panel's half of the agent: the panel consumes the
 * backend's streamed turns with `for await`, exactly the way pydantic-ai PRODUCES them
 * with async generators (Python side: 04a, cited to ADVANCED §15/§16/§7).
 *
 * Twin of 04a_python_async_generators.py — same concepts, same order, same answers.
 * Watch the shapes line up:
 *     def gen(): yield     ⇄  function* gen() { yield }
 *     async def / await    ⇄  async function / await
 *     async def: yield     ⇄  async function* () { yield }
 *     async for x in g     ⇄  for await (const x of g)
 *     asyncio.gather(*t)   ⇄  Promise.all([...])
 *
 * HOW TO USE THIS FILE
 * --------------------
 * Each exercise has exactly ONE blank: the token  ____  (four underscores).
 * Replace every  ____  with the code that makes the exercise's GOAL true.
 * An unfilled  ____  is an undefined name → TODO.   ✓ PASS · … TODO · ✗ FAIL
 *
 * HOW TO RUN IT  (no installs — Node 24 strips the types and runs it)
 * -------------------------------------------------------------------
 * From the repo root (/Users/adamsohn/Projects/detect-study):
 *
 *     node worksheets/04b_typescript_async_generators.ts
 *
 * Re-run after each blank. Goal: a green board (exit code 0).
 */

// --------------------------------------------------------------------------- //
//  harness — don't edit until the bottom                                       //
// --------------------------------------------------------------------------- //
type Exercise = { name: string; expected: unknown; fn: () => unknown | Promise<unknown> };
const EXERCISES: Exercise[] = [];

function ex(name: string, expected: unknown, fn: () => unknown | Promise<unknown>): void {
  EXERCISES.push({ name, expected, fn });
}

function eq(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== typeof b || a === null || b === null) return false;
  if (typeof a === 'object') {
    const ao = a as Record<string, unknown>;
    const bo = b as Record<string, unknown>;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    const ak = Object.keys(ao);
    if (ak.length !== Object.keys(bo).length) return false;
    return ak.every((k) => eq(ao[k], bo[k]));
  }
  return false;
}

// =========================================================================== //
//  GENERATORS (sync)                                                          //
// =========================================================================== //

// 1. BASIC GENERATOR — function* + yield produces a lazy stream --------------
// GOAL: spreading the generator gives [1, 2, 3].
// HINT:  2
ex('ex01_basic_generator', [1, 2, 3], () => {
  function* gen() {
    yield 1;
    yield 2;
    yield 3;
  }
  return [...gen()];
});

// 2. GENERATOR over a LOOP ----------------------------------------------------
// GOAL: the squares 0,1,4,9.
// HINT:  i * i
ex('ex02_generator_loop', [0, 1, 4, 9], () => {
  function* squares(n: number) {
    for (let i = 0; i < n; i++) yield i**2;
  }
  return [...squares(4)];
});

// 3. LAZY — an infinite generator, pulled with .next() only 3 times ----------
// GOAL: the first three naturals → [0, 1, 2].  (the generator never ends; we
//       only call .next() inside the bounded loop)
// HINT:  3
ex('ex03_lazy_take', [0, 1, 2], () => {
  function* naturals() {
    let i = 0;
    while (true) yield i++;
  }
  const it = naturals();
  const out: number[] = [];
  for (let k = 0; k < 3; k++) out.push(it.next().value!);
  return out;
});

// 4. yield* — delegate to another generator ----------------------------------
// GOAL: [1, 2, 3, 4].
// HINT:  ab()
ex('ex04_yield_star', [1, 2, 3, 4], () => {
  function* ab() {
    yield 1;
    yield 2;
  }
  function* chained() {
    yield* ab();
    yield 3;
    yield 4;
  }
  return [...chained()];
});

// 5. consume a generator, then reduce ----------------------------------------
// GOAL: sum of the squares of [1,2,3] → 14.
// HINT:  b
ex('ex05_gen_reduce', 14, () => {
  const nums = [1, 2, 3];
  function* squares() {
    for (const x of nums) yield x * x;
  }
  return [...squares()].reduce((a, b) => a + b, 0);
});

// =========================================================================== //
//  ASYNC / AWAIT                                                              //
// =========================================================================== //

// 6. BASIC async/await --------------------------------------------------------
// GOAL: await the async function → 42.
// HINT:  42
ex('ex06_async_await', 42, async () => {
  async function answer(): Promise<number> {
    return 42;
  }
  return await answer();
});

// 7. await a delayed promise (setTimeout) ------------------------------------
// GOAL: after the (zero-ms) wait, return 'done'.
// HINT:  'done'
ex('ex07_await_delay', 'done', async () => {
  const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
  await wait(0);
  return 'done';
});

// 8. Promise.all — run promises CONCURRENTLY, results in order ---------------
// GOAL: [1, 4, 9].
// HINT:  [square(1), square(2), square(3)]
ex('ex08_promise_all', [1, 4, 9], async () => {
  const square = async (x: number) => x * x;
  return await Promise.all([square(1), square(2), square(3)]);
});

// 9. Promise.all over a MAPPED array (the spread idiom) ----------------------
// GOAL: [0, 1, 4, 9].
// HINT:  square(i)
ex('ex09_promise_all_map', [0, 1, 4, 9], async () => {
  const square = async (x: number) => x * x;
  const tasks = [0, 1, 2, 3].map(square);
  return await Promise.all(tasks);
});

// 10. SEQUENTIAL awaits — await inside a loop (one at a time) -----------------
// GOAL: total of awaited values → 6.
// HINT:  fetch(n)
ex('ex10_sequential', 6, async () => {
  const fetch = async (x: number) => x;
  let total = 0;
  for (const n of [1, 2, 3]) {
    total += await fetch(n);
  }
  return total;
});

// 11. ASYNC ERROR HANDLING — try/catch around await --------------------------
// GOAL: catching the error returns 'caught'.
// HINT:  'caught'
ex('ex11_async_error', 'caught', async () => {
  async function boom(): Promise<number> {
    throw new Error('nope');
  }
  try {
    await boom();
  } catch {
    return 'caught';
  }
  return 'no error';
});

// 12. TIMEOUT via Promise.race — first to settle wins ------------------------
// GOAL: the 1000ms task loses to the 10ms one → 'timeout'.
// HINT:  'timeout'
ex('ex12_timeout', 'timeout', async () => {
  const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
  const slow = wait(1000).then(() => 'finished');
  const timeout = wait(10).then(() => 'timeout');
  return await Promise.race([slow, timeout]);
});

// =========================================================================== //
//  ASYNC GENERATORS  (the streaming core)                                     //
// =========================================================================== //

// 13. ASYNC GENERATOR — async function* + yield, consumed with `for await` ---
// GOAL: [1, 2, 3].
// HINT:  2
ex('ex13_async_gen', [1, 2, 3], async () => {
  async function* stream() {
    yield 1;
    yield 2;
    yield 3;
  }
  const out: number[] = [];
  for await (const x of stream()) out.push(x);
  return out;
});

// 14. ASYNC GENERATOR over a loop, awaiting between yields --------------------
// GOAL: [0, 10, 20].
// HINT:  stream(3)
ex('ex14_async_gen_loop', [0, 10, 20], async () => {
  const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
  async function* stream(n: number) {
    for (let i = 0; i < n; i++) {
      await wait(0);
      yield i * 10;
    }
  }
  const out: number[] = [];
  for await (const x of stream(3)) out.push(x);
  return out;
});

// 15. STREAMING — accumulate deltas as they arrive ---------------------------
// GOAL: glue the pieces into 'hello world'.  (this is exactly how the side panel
//       will consume the agent's streamed SSE chunks in Lesson 03)
// HINT:  piece
ex('ex15_stream_accumulate', 'hello world', async () => {
  async function* deltas() {
    for (const piece of ['hello', ' ', 'world']) yield piece;
  }
  let acc = '';
  for await (const piece of deltas()) acc += piece;
  return acc;
});

// 16. Array.fromAsync — collect an async stream into an array ----------------
// GOAL: [0, 1, 2, 3].
// HINT:  stream(4)
ex('ex16_array_from_async', [0, 1, 2, 3], async () => {
  async function* stream(n: number) {
    for (let i = 0; i < n; i++) yield i;
  }
  return await Array.fromAsync(stream(4));
});

// =========================================================================== //
//  RESOURCES & RESILIENCE                                                     //
// =========================================================================== //

// 17. try / finally — setup / body / teardown (TS's `async with`) ------------
// GOAL: the log records enter → body → exit in order.  (Python uses `async with`;
//       TS uses try/finally — or `await using` — for the same guaranteed teardown)
// HINT:  'exit'
ex('ex17_try_finally', ['enter', 'body', 'exit'], async () => {
  const log: string[] = [];
  async function scope(body: () => void) {
    log.push('enter');
    try {
      body();
    } finally {
      log.push('exit');
    }
  }
  await scope(() => log.push('body'));
  return log;
});

// 18. Promise.allSettled — collect results even if some reject ----------------
// GOAL: ['ok', 'err'] — a rejection comes back as a value, not a throw.
//       (the analog of Python's gather(return_exceptions=True))
// HINT:  'err'
ex('ex18_all_settled', ['ok', 'err'], async () => {
  const good = async () => 'ok';
  const bad = async () => {
    throw new Error('boom');
  };
  const results = await Promise.allSettled([good(), bad()]);
  return results.map((r) => (r.status === 'fulfilled' ? r.value : 'err'));
});

// 19. BREAK out of an infinite async stream early ----------------------------
// GOAL: take values until x reaches 3 → [0, 1, 2].
// HINT:  3
ex('ex19_async_gen_break', [0, 1, 2], async () => {
  async function* naturals() {
    let i = 0;
    while (true) yield i++;
  }
  const out: number[] = [];
  for await (const x of naturals()) {
    if (x >= 3) break;
    out.push(x);
  }
  return out;
});

// 20. GENERATOR CLEANUP — finally runs on .return() --------------------------
// GOAL: ['a','b','cleanup'] — returning the generator early triggers its finally.
// HINT:  'cleanup'
ex('ex20_generator_finally', ['a', 'b', 'cleanup'], () => {
  const log: string[] = [];
  function* gen() {
    try {
      yield 'a';
      yield 'b';
    } finally {
      log.push('cleanup');
    }
  }
  const g = gen();
  log.push(g.next().value as string);
  log.push(g.next().value as string);
  g.return(undefined); // triggers the finally (like Python's g.close())
  return log;
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                  //
// =========================================================================== //
const show = (v: unknown): string => (v === undefined ? 'undefined' : JSON.stringify(v));

async function run(): Promise<number> {
  let passed = 0;
  let todo = 0;
  let failed = 0;
  console.log('\n  WORKSHEET 04b — TypeScript Async & Generators\n  ' + '─'.repeat(48));
  for (const { name, expected, fn } of EXERCISES) {
    let got: unknown;
    try {
      got = await fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes('____')) {
        todo++;
        console.log(`  …  ${name.padEnd(28)} TODO  (still a ____ to fill)`);
        continue;
      }
      failed++;
      console.log(`  ✗  ${name.padEnd(28)} FAIL  (${msg})`);
      continue;
    }
    if (eq(got, expected)) {
      passed++;
      console.log(`  ✓  ${name.padEnd(28)} PASS`);
    } else {
      failed++;
      console.log(`  ✗  ${name.padEnd(28)} FAIL  got ${show(got)}, want ${show(expected)}`);
    }
  }
  console.log('  ' + '─'.repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

run().then((code) => process.exit(code));
