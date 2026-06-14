/**
 * WORKSHEET 08b — TypeScript Function Args & Idioms
 * =================================================
 *   default & rest params · spread · destructuring · ?? · ?. · try/finally
 *
 * This is the COUSIN (not a strict twin) of 08a_python_args_with.py. Python's
 * *args/**kwargs/`with` don't translate one-to-one, so this drills the TS idioms that
 * do the same JOBS. Worth knowing exactly where they diverge:
 *
 *     py  def f(*args)              <->  ts  function f(...args: number[])
 *     py  def f(**kwargs)           <->  ts  function f(opts: {...})   (the "options object")
 *     py  f(*list)  / f(**dict)     <->  ts  f(...arr)  / f({...obj})
 *     py  a, *rest = xs             <->  ts  const [a, ...rest] = xs
 *     py  {**a, **b} / [*a, *b]     <->  ts  {...a, ...b} / [...a, ...b]
 *     py  x if x is not None else y <->  ts  x ?? y        (nullish coalescing)
 *     py  obj.attr (may be None)    <->  ts  obj?.attr      (optional chaining)
 *     py  with ... :  (__exit__)    <->  ts  try { ... } finally { ... }
 *
 * HOW TO USE THIS FILE
 * --------------------
 * Each exercise has exactly ONE blank: the token  ____  (four underscores).
 * Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
 * write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
 *     ✓ PASS · … TODO · ✗ FAIL (got vs want shown)
 *
 * HOW TO RUN IT
 * -------------
 * From the repo root (/Users/adamsohn/Projects/detect-study):
 *
 *     npx tsx worksheets/08b_typescript_args_idioms.ts
 *     # or:  deno run worksheets/08b_typescript_args_idioms.ts
 *
 * Re-run after each blank. Goal: a green board (exit code 0). No imports needed.
 */

// --------------------------------------------------------------------------- //
//  harness — you don't need to edit anything until the bottom                  //
// --------------------------------------------------------------------------- //
// `____` is intentionally NOT declared anywhere. Referencing it at runtime throws
// ReferenceError("____ is not defined"), which the scoreboard catches as TODO.
declare const ____: any;
type Exercise = { name: string; fn: () => unknown; expected: unknown };
const EXERCISES: Exercise[] = [];
function exercise(name: string, expected: unknown, fn: () => unknown) {
  EXERCISES.push({ name, fn, expected });
}

// =========================================================================== //
//  DEFAULTS, REST PARAMS, OPTIONS OBJECT                                       //
// =========================================================================== //

// 1. DEFAULT PARAMETER — used when the caller omits it -----------------------
// GOAL: greet("Sam") with the default greeting -> "Hi, Sam!".
// HINT:  "Hi"           (the default value of the greeting parameter)
exercise("ex01_default_param", "Hi, Sam!", () => {
  function greet(name: string, greeting: string = ____): string {
    return `${greeting}, ${name}!`;
  }
  return greet("Sam");
});

// 2. REST PARAMS — gather extra args into an array (TS's *args) --------------
// GOAL: total(1, 2, 3) -> 6.  (function total(...nums) collects them.)
// HINT:  1, 2, 3
exercise("ex02_rest_params", 6, () => {
  function total(...nums: number[]): number {
    return nums.reduce((a, b) => a + b, 0);
  }
  return total(____);
});

// 3. OPTIONS OBJECT — TS's answer to **kwargs: a destructured object param ---
// GOAL: describe({name:"Sam", age:30}) -> "Sam is 30".
// HINT:  30             (the age field of the argument object)
exercise("ex03_options_object", "Sam is 30", () => {
  function describe({ name, age }: { name: string; age: number }): string {
    return `${name} is ${age}`;
  }
  return describe({ name: "Sam", age: ____ });
});

// 4. SPREAD a list into POSITIONAL params (... at the call site) -------------
// GOAL: add(...[1,2,3]) fills a, b, c -> 6.
// HINT:  args           (spread the array: add(...args))
exercise("ex04_spread_call", 6, () => {
  function add(a: number, b: number, c: number): number {
    return a + b + c;
  }
  const args = [1, 2, 3];
  return add(...____);
});

// 5. DEFAULT INSIDE A DESTRUCTURED PARAM — "keyword-only with a default" -----
// GOAL: connect({host:"db", secure:true}) -> "db secure=true".
// HINT:  true
exercise("ex05_param_default", "db secure=true", () => {
  function connect({ host, secure = false }: { host: string; secure?: boolean }): string {
    return `${host} secure=${secure}`;
  }
  return connect({ host: "db", secure: ____ });
});

// =========================================================================== //
//  DESTRUCTURING — unpack arrays & objects                                     //
// =========================================================================== //

// 6. ARRAY DESTRUCTURE — name the elements -----------------------------------
// GOAL: const [a, b, c] = [1,2,3]; return b -> 2.
// HINT:  b
exercise("ex06_array_destructure", 2, () => {
  const point = [1, 2, 3];
  const [a, b, c] = point;
  return ____;
});

// 7. REST IN DESTRUCTURING — grab "the rest" as an array --------------------
// GOAL: const [first, ...rest] = [1,2,3,4]; return rest -> [2,3,4].
// HINT:  rest           (the ...variable soaks up everything after first)
exercise("ex07_rest_destructure", [2, 3, 4], () => {
  const [first, ...rest] = [1, 2, 3, 4];
  return ____;
});

// 8. OBJECT DESTRUCTURE — pull fields out by name ----------------------------
// GOAL: const {name, age} = user; return name -> "Sam".
// HINT:  name
exercise("ex08_object_destructure", "Sam", () => {
  const user = { name: "Sam", age: 30 };
  const { name, age } = user;
  return ____;
});

// 9. DESTRUCTURE + RENAME — bind a field to a different name -----------------
// GOAL: const {x: a, y: b} = {x:1, y:2}; return a + b -> 3.
// HINT:  a + b          (a came from x, b came from y)
exercise("ex09_destructure_rename", 3, () => {
  const obj = { x: 1, y: 2 };
  const { x: a, y: b } = obj;
  return ____;
});

// 10. SWAP — exchange two values via array destructuring ---------------------
// GOAL: swap a=1, b=2 -> [2, 1].
// HINT:  [b, a]
exercise("ex10_swap", [2, 1], () => {
  let a = 1, b = 2;
  [a, b] = [b,a];
  return [a, b];
});

// =========================================================================== //
//  SPREAD MERGING — {...} for objects, [...] for arrays                        //
// =========================================================================== //

// 11. OBJECT MERGE — later spread wins on conflicts --------------------------
// GOAL: {a:1,b:2} merged with {b:3} -> b is 3.
// HINT:  ...defaults, ...override
exercise("ex11_object_merge", 3, () => {
  const defaults = { a: 1, b: 2 };
  const override = { b: 3 };
  const merged = { ...defaults, ...override };
  return merged.b;
});

// 12. ARRAY MERGE — flatten two arrays into one ------------------------------
// GOAL: [1,2] and [3,4] -> [1,2,3,4].
// HINT:  ...a, ...b
exercise("ex12_array_merge", [1, 2, 3, 4], () => {
  const a = [1, 2];
  const b = [3, 4];
  return [...a, ...b];
});

// =========================================================================== //
//  NULLISH HANDLING — ?? and ?.                                                //
// =========================================================================== //

// 13. NULLISH COALESCING — fall back ONLY on null/undefined ------------------
// GOAL: withDefault(null) -> 10.
// WHY:  use ?? (not ||) so a real 0 or "" is NOT replaced — only null/undefined is.
// HINT:  val ?? 10
exercise("ex13_nullish", 10, () => {
  function withDefault(val: number | null | undefined): number {
    return val ?? 10;
  }
  return withDefault(null);
});

// 14. OPTIONAL CHAINING — read through maybe-missing objects safely ----------
// GOAL: read a deeply-optional city; when absent, fall back to "unknown".
// HINT:  user.profile?.city ?? "unknown"   (?. short-circuits to undefined)
exercise("ex14_optional_chaining", "unknown", () => {
  const user: { profile?: { city?: string } } = {};
  return user.profile?.city ?? "unknown";
});

// =========================================================================== //
//  TEARDOWN — try/finally (JS's `with`) and the wrapper pattern                //
// =========================================================================== //

// 15. try / finally — cleanup ALWAYS runs (JS's context-manager job) --------
// GOAL: using the resource logs ["open", "use", "close"] in order.
// HINT:  "close"        (finally runs on the way out, no matter what)
exercise("ex15_try_finally", ["open", "use", "close"], () => {
  const log: string[] = [];
  function useResource(): void {
    log.push("open");
    try {
      log.push("use");
      return; // even though we return here...
    } finally {
      log.push("close"); // ...this still runs
    }
  }
  useResource();
  return log;
});

// 16. finally RUNS EVEN ON ERROR — the whole point of teardown ---------------
// GOAL: an error is thrown and caught, yet cleanup still ran -> ["caught","cleanup"].
// HINT:  "cleanup"
exercise("ex16_finally_on_error", ["caught", "cleanup"], () => {
  const log: string[] = [];
  try {
    throw new Error("boom");
  } catch {
    log.push("caught");
  } finally {
    log.push(____);
  }
  return log;
});

// 17. MULTIPLE RETURN VALUES — return a tuple, destructure it ----------------
// GOAL: minMax([3,1,4,1,5]) -> destructure to lo=1, hi=5; return [1, 5].
// HINT:  [lo, hi]
exercise("ex17_tuple_return", [1, 5], () => {
  function minMax(nums: number[]): [number, number] {
    return [Math.min(...nums), Math.max(...nums)];
  }
  const [lo, hi] = minMax([3, 1, 4, 1, 5]);
  return ____;
});

// 18. WRAPPER PATTERN — a HOF that owns setup/teardown (functional `with`) ---
// GOAL: withResource runs your body between open/close -> ["open","use","close"].
// HINT:  "use"          (your body runs in the middle, wrapped by open/close)
exercise("ex18_wrapper", ["open", "use", "close"], () => {
  function withResource<T>(body: (log: string[]) => T): string[] {
    const log: string[] = [];
    log.push("open");
    try {
      body(log);
    } finally {
      log.push("close");
    }
    return log;
  }
  return withResource((log) => log.push(____));
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                 //
// =========================================================================== //
function eq(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
function run(): number {
  let passed = 0, todo = 0, failed = 0;
  console.log("\n  WORKSHEET 08b — TypeScript Function Args & Idioms\n  " + "─".repeat(48));
  for (const { name, fn, expected } of EXERCISES) {
    let got: unknown;
    try {
      got = fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes("____")) {
        todo++;
        console.log(`  …  ${name.padEnd(26)} TODO  (still a ____ to fill)`);
        continue;
      }
      failed++;
      console.log(`  ✗  ${name.padEnd(26)} FAIL  (${msg})`);
      continue;
    }
    if (eq(got, expected)) {
      passed++;
      console.log(`  ✓  ${name.padEnd(26)} PASS`);
    } else {
      failed++;
      console.log(`  ✗  ${name.padEnd(26)} FAIL  got ${JSON.stringify(got)}, want ${JSON.stringify(expected)}`);
    }
  }
  console.log("  " + "─".repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

process.exit(run());
