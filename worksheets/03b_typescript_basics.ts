/**
 * WORKSHEET 03b — TypeScript Basics  (control flow · loops · strings · functions · arrays · reduce)
 * ================================================================================================
 *
 * The TWIN of 03a_python_basics.py — same 24 exercises, same order, same expected answers.
 * Do one, then the other, and watch the same idea change shape across the two languages:
 *     comprehension  ⇄  .map() / .filter()
 *     functools.reduce  ⇄  .reduce()
 *     f"{x}"  ⇄  `${x}`
 *     sorted(key=...)  ⇄  .sort((a, b) => ...)
 *
 * HOW TO USE THIS FILE
 * --------------------
 * Each exercise has exactly ONE blank: the token  ____  (four underscores).
 * Replace every  ____  with the code that makes the exercise's GOAL true.
 *
 * The file ALWAYS runs — an unfilled  ____  is an undefined name the harness catches as TODO.
 *     ✓ PASS · … TODO · ✗ FAIL (got vs want shown)
 *
 * HOW TO RUN IT  (no installs — Node 24 strips the types and runs it)
 * -------------------------------------------------------------------
 * From the repo root (/Users/adamsohn/Projects/detect-study):
 *
 *     node worksheets/03b_typescript_basics.ts
 *
 * Re-run after each blank. Goal: a green board (exit code 0). Watch your editor's red
 * squiggles too — on TypeScript, the types are a second scoreboard.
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
//  CONTROL FLOW                                                                //
// =========================================================================== //

// 1. if / else if / else — classify a number's sign --------------------------
// GOAL: sign(-5) returns 'neg'. Fill the FIRST condition.
// HINT:  n < 0
ex('ex01_if_else', 'neg', () => {
  function sign(n: number): string {
    if (n < 0) return 'neg';
    if (n === 0) return 'zero';
    return 'pos';
  }
  return sign(-5);
});

// 2. TERNARY — one-line conditional value ------------------------------------
// GOAL: label 4 as 'even'.
// HINT:  n % 2 === 0
ex('ex02_ternary', 'even', () => {
  const n = 4;
  return n % 2 === 0 ? 'even' : 'odd';
});

// 3. GUARD CLAUSE — bail early on a bad input --------------------------------
// GOAL: dividing by zero returns 0.
// HINT:  0
ex('ex03_guard', 0, () => {
  function safeDiv(a: number, b: number): number {
    if (b === 0) return 0;
    return a / b;
  }
  return safeDiv(10, 0);
});

// 4. switch — dispatch on a value --------------------------------------------
// GOAL: an unknown day code falls through to '?'.
// HINT:  '?'           (default: is the wildcard)
ex('ex04_switch', '?', () => {
  function dayName(code: number): string {
    switch (code) {
      case 1:
        return 'Mon';
      case 2:
        return 'Tue';
      default:
        return '?';
    }
  }
  return dayName(9);
});

// =========================================================================== //
//  LOOPS                                                                       //
// =========================================================================== //

// 5. for...of + ACCUMULATE — sum a list by hand ------------------------------
// GOAL: total of [1,2,3] is 6.
// HINT:  total + n
ex('ex05_for_sum', 6, () => {
  const nums = [1, 2, 3];
  let total = 0;
  for (const n of nums) {
    total = total + n;
  }
  return total;
});

// 6. while — repeat until a condition flips ----------------------------------
// GOAL: collect [5,4,3,2,1]. (n -= 1 keeps it finite)
// HINT:  n
ex('ex06_while', [5, 4, 3, 2, 1], () => {
  let n = 5;
  const out: number[] = [];
  while (n > 0) {
    out.push(n);
    n -= 1;
  }
  return out;
});

// 7. index AND value together (.forEach) -------------------------------------
// GOAL: '0:a,1:b,2:c'.
// HINT:  `${i}:${ch}`     (a template literal — backticks!)
ex('ex07_index_value', '0:a,1:b,2:c', () => {
  const items = ['a', 'b', 'c'];
  const parts: string[] = [];
  items.forEach((ch, i) => {
    parts.push(`${i}:${ch}`);
  });
  return parts.join(',');
});

// 8. continue — skip items mid-loop ------------------------------------------
// GOAL: keep only the non-negative numbers → [1,3,5].
// HINT:  n
ex('ex08_continue', [1, 3, 5], () => {
  const nums = [1, -2, 3, -4, 5];
  const kept: number[] = [];
  for (const n of nums) {
    if (n < 0) continue;
    kept.push(n);
  }
  return kept;
});

// =========================================================================== //
//  STRING METHODS                                                             //
// =========================================================================== //

// 9. split — string → array ---------------------------------------------------
// GOAL: ['a','b','c'].
// HINT:  s.split(',')
ex('ex09_split', ['a', 'b', 'c'], () => {
  const s = 'a,b,c';
  return s.split(",");
});

// 10. join — array → string ---------------------------------------------------
// GOAL: 'a-b-c'.
// HINT:  parts.join('-')
ex('ex10_join', 'a-b-c', () => {
  const parts = ['a', 'b', 'c'];
  return parts.join('-');
});

// 11. trim + toLowerCase — normalize -----------------------------------------
// GOAL: '  HeLLo  ' → 'hello'.
// HINT:  s.trim().toLowerCase()
ex('ex11_trim_lower', 'hello', () => {
  const s = '  HeLLo  ';
  return s.trim().toLowerCase();
});

// 12. replace — swap a substring ---------------------------------------------
// GOAL: 'foo bar' → 'foo baz'.
// HINT:  s.replace('bar', 'baz')
ex('ex12_replace', 'foo baz', () => {
  const s = 'foo bar';
  return s.replace("bar", "baz");
});

// 13. slice — first 3 characters ---------------------------------------------
// GOAL: 'typescript' → 'typ'.
// HINT:  s.slice(0, 3)
ex('ex13_slice', 'typ', () => {
  const s = 'typescript';
  return s.slice(0,3);
});

// =========================================================================== //
//  FUNCTIONS                                                                  //
// =========================================================================== //

// 14. DEFAULT PARAMETER -------------------------------------------------------
// GOAL: greet('Sam') uses the default → 'Hi, Sam!'.
// HINT:  'Hi'
ex('ex14_default_param', 'Hi, Sam!', () => {
  function greet(name: string, greeting: string = "Hi"): string {
    return `${greeting}, ${name}!`;
  }
  return greet('Sam');
});

// 15. REST params (...args) — variable number of arguments -------------------
// GOAL: total(1,2,3) → 6.
// HINT:  1, 2, 3
ex('ex15_rest', 6, () => {
  function total(...nums: number[]): number {
    return nums.reduce((a, b) => a + b, 0);
  }
  return total(1,2,3);
});

// 16. arrow fn + HIGHER-ORDER — pass a function as a value -------------------
// GOAL: apply the "square" function to 4 → 16.
// HINT:  (y) => y * y
ex('ex16_arrow_hof', 16, () => {
  function apply(fn: (x: number) => number, x: number): number {
    return fn(x);
  }
  return apply((x) => x ** 2, 4);
});

// 17. CLOSURE — an inner fn that remembers `n` -------------------------------
// GOAL: makeAdder(5) then add 10 → 15.
// HINT:  n
ex('ex17_closure', 15, () => {
  function makeAdder(n: number): (x: number) => number {
    return (x) => x + n;
  }
  const add5 = makeAdder(5);
  return add5(10);
});

// =========================================================================== //
//  ARRAY METHODS  (+ reduce)                                                  //
// =========================================================================== //

// 18. .map — transform every element -----------------------------------------
// GOAL: double each → [2,4,6].
// HINT:  nums.map((x) => x * 2)
ex('ex18_map', [2, 4, 6], () => {
  const nums = [1, 2, 3];
  return nums.map(x => x*2);
});

// 19. .filter — keep some elements -------------------------------------------
// GOAL: positives only → [2,4].
// HINT:  nums.filter((x) => x > 0)
ex('ex19_filter', [2, 4], () => {
  const nums = [-1, 2, -3, 4];
  return nums.filter(x => x > 0);
});

// 20. .reduce — collapse an array to one value -------------------------------
// GOAL: product of [1,2,3,4] → 24.  (1 is the initial accumulator)
// HINT:  (a, b) => a * b
ex('ex20_reduce_product', 24, () => {
  const nums = [1, 2, 3, 4];
  return nums.reduce((acc, curr) => acc * curr, 1);
});

// 21. .reduce — build an object (group by parity) ----------------------------
// GOAL: { odd: [1,3,5], even: [2,4,6] }.
// HINT:  n % 2 === 0 ? 'even' : 'odd'     (the bucket key for n)
ex('ex21_reduce_group', { odd: [1, 3, 5], even: [2, 4, 6] }, () => {
  const nums = [1, 2, 3, 4, 5, 6];
  function grouper(acc: Record<string, number[]>, n: number): Record<string, number[]> {
    const key = n % 2 === 0 ? "even" : "odd";
    (acc[key] ??= []).push(n);
    return acc;
  }
  return nums.reduce(grouper, {});
});

// 22. .sort(comparator) — order by a derived measure -------------------------
// GOAL: sort words by length → ['a','bb','ccc'].
// HINT:  a.length - b.length     (negative = a first; spread copies so we don't mutate)
ex('ex22_sort', ['a', 'bb', 'ccc'], () => {
  const words = ['ccc', 'a', 'bb'];
  return [...words].sort((a, b) => a.length - b.length);
});

// 23. .some — is there at least one? -----------------------------------------
// GOAL: true if any number is negative.
// HINT:  (x) => x < 0
ex('ex23_some', true, () => {
  const nums = [1, -2, 3];
  return nums.some(x => x < 0);
});

// 24. .flat — array of arrays → one array ------------------------------------
// GOAL: [[1,2],[3],[4,5]] → [1,2,3,4,5].
// HINT:  m.flat()
ex('ex24_flat', [1, 2, 3, 4, 5], () => {
  const m = [[1, 2], [3], [4, 5]];
  return m.flatMap(x => x);
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                  //
// =========================================================================== //
const show = (v: unknown): string => (v === undefined ? 'undefined' : JSON.stringify(v));

async function run(): Promise<number> {
  let passed = 0;
  let todo = 0;
  let failed = 0;
  console.log('\n  WORKSHEET 03b — TypeScript Basics\n  ' + '─'.repeat(48));
  for (const { name, expected, fn } of EXERCISES) {
    let got: unknown;
    try {
      got = await fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes('____')) {
        todo++;
        console.log(`  …  ${name.padEnd(24)} TODO  (still a ____ to fill)`);
        continue;
      }
      failed++;
      console.log(`  ✗  ${name.padEnd(24)} FAIL  (${msg})`);
      continue;
    }
    if (eq(got, expected)) {
      passed++;
      console.log(`  ✓  ${name.padEnd(24)} PASS`);
    } else {
      failed++;
      console.log(`  ✗  ${name.padEnd(24)} FAIL  got ${show(got)}, want ${show(expected)}`);
    }
  }
  console.log('  ' + '─'.repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

run().then((code) => process.exit(code));
