/**
 * WORKSHEET 09b — TypeScript Arrays & Lookups  (index · slice · array methods · map/filter)
 * =========================================================================================
 *
 * The TWIN of 09a_python_lists_lookups.py — same 18 exercises, same order, same expected
 * answers. Do the Python one, then this, and feel where the two languages DON'T line up:
 *
 *     py  nums[-1]            <->  ts  nums.at(-1)      (nums[-1] is undefined in JS!)
 *     py  nums[1:3]           <->  ts  nums.slice(1, 3)
 *     py  nums[::2]           <->  ts  nums.filter((_, i) => i % 2 === 0)  (no step!)
 *     py  nums[::-1]          <->  ts  [...nums].reverse()
 *     py  nums.count(x)       <->  ts  nums.filter(n => n === x).length    (no count!)
 *     py  x in nums           <->  ts  nums.includes(x)   (`in` checks INDEXES in JS!)
 *     py  enumerate(xs)       <->  ts  xs.entries()
 *     py  zip(a, b)           <->  ts  a.map((x, i) => [x, b[i]])          (no zip!)
 *     py  max(xs, key=len)    <->  ts  xs.reduce((a, b) => ... )           (no key=!)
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
 *     npx tsx worksheets/09b_typescript_lists_lookups.ts
 *     # or:  deno run worksheets/09b_typescript_lists_lookups.ts
 *
 * Re-run after each blank. Goal: a green board (exit code 0). No imports needed.
 */

// --------------------------------------------------------------------------- //
//  harness — you don't need to edit anything until the bottom                  //
// --------------------------------------------------------------------------- //
// `____` is intentionally NOT declared anywhere. Referencing it at runtime throws
// ReferenceError("____ is not defined"), which the scoreboard catches and reports as
// TODO. Your editor will flag each ____ in red — that's expected; it's the blank.
declare const ____: any;
type Exercise = { name: string; fn: () => unknown; expected: unknown };
const EXERCISES: Exercise[] = [];
function exercise(name: string, expected: unknown, fn: () => unknown) {
  EXERCISES.push({ name, fn, expected });
}

// =========================================================================== //
//  INDEXING & SLICING — reach into an array                                    //
// =========================================================================== //

// 1. INDEX — zero-based access ------------------------------------------------
// GOAL: the 2nd element of [10,20,30] -> 20.
// HINT:  1              (index 1 is the second item)
exercise("ex01_index", 20, () => {
  const nums = [10, 20, 30];
  return nums[1];
});

// 2. NEGATIVE INDEX — count from the end (use .at, NOT [-1]) -----------------
// GOAL: the LAST element of [10,20,30] -> 30.
// HINT:  -1             (nums[-1] is undefined in JS — nums.at(-1) does it right)
exercise("ex02_negative_index", 30, () => {
  const nums = [10, 20, 30];
  return nums.at(-1);
});

// 3. SLICE — a sub-array slice(start, stop) (stop is EXCLUSIVE) --------------
// GOAL: items 1 and 2 of [1,2,3,4,5] -> [2, 3].
// HINT:  1, 3           (slice(1, 3): start at 1, stop before 3)
exercise("ex03_slice", [2, 3], () => {
  const nums = [1, 2, 3, 4, 5];
  return nums.slice(1,3);
});

// 4. EVERY OTHER — JS slice has NO step; filter by index instead -------------
// GOAL: [1,2,3,4,5] -> [1, 3, 5].
// HINT:  i % 2 === 0    (keep elements at even indexes)
exercise("ex04_every_other", [1, 3, 5], () => {
  const nums = [1, 2, 3, 4, 5];
  return nums.filter((_, i) => i%2 == 0);
});

// 5. REVERSE — copy first (reverse() mutates!), then flip --------------------
// GOAL: [1,2,3,4,5] -> [5,4,3,2,1].
// HINT:  [...nums].reverse()    (spread to a copy so you don't wreck the original)
exercise("ex05_reverse", [5, 4, 3, 2, 1], () => {
  const nums = [1, 2, 3, 4, 5];
  return [...nums].reverse();
});

// =========================================================================== //
//  MUTATING METHODS — change an array in place                                 //
// =========================================================================== //

// 6. push — add ONE item to the end ------------------------------------------
// GOAL: [1,2] then push -> [1,2,3].
// HINT:  3
exercise("ex06_push", [1, 2, 3], () => {
  const nums = [1, 2];
  nums.push(3);
  return nums;
});

// 7. splice(i, 1) — remove AND return the item at an index ------------------
// GOAL: remove the first item of [1,2,3] -> returns 1.
// HINT:  0              (splice(0, 1) cuts index 0; shift() also removes the first)
exercise("ex07_remove_at", 1, () => {
  const nums = [1, 2, 3];
  return nums.splice(0, 1)[0];
});

// 8. splice(i, 0, x) — INSERT x before index i ------------------------------
// GOAL: insert into [1,3] so it becomes [1,2,3].
// HINT:  2              (splice(1, 0, 2) slots 2 in at index 1)
exercise("ex08_insert", [1, 2, 3], () => {
  const nums = [1, 3];
  nums.splice(1, 0, 2);
  return nums;
});

// 9. indexOf(x) — find the position of a value -------------------------------
// GOAL: where is 20 in [10,20,30]? -> 1.
// HINT:  20
exercise("ex09_index_of", 1, () => {
  const nums = [10, 20, 30];
  return nums.indexOf(20);
});

// 10. COUNT — JS has no count(); filter then take .length -------------------
// GOAL: how many 2s in [1,2,2,3,2]? -> 3.
// HINT:  2
exercise("ex10_count", 3, () => {
  const nums = [1, 2, 2, 3, 2];
  return nums.filter((n) => n === 2).length;
});

// 11. SPREAD-PUSH — add MANY items at once -----------------------------------
// GOAL: [1,2] then add 3 and 4 -> [1,2,3,4].
// HINT:  [3, 4]         (push(...[3,4]) spreads the array into push)
exercise("ex11_extend", [1, 2, 3, 4], () => {
  const nums = [1, 2];
  nums.push(...[3,4]);
  return nums;
});

// =========================================================================== //
//  LOOKUP & MEMBERSHIP                                                          //
// =========================================================================== //

// 12. includes — is a VALUE present? (not `in`, which checks indexes!) -------
// GOAL: is 2 in [1,2,3]? -> true.
// HINT:  2              (nums.includes(2); `2 in nums` would ask "is index 2 valid")
exercise("ex12_includes", true, () => {
  const nums = [1, 2, 3];
  return nums.includes(2);
});

// 13. 2D ACCESS — grid[row][col] ---------------------------------------------
// GOAL: row 1, col 2 of a 3x3 grid -> 6.
// HINT:  2              (grid[1] is [4,5,6]; you want its index 2)
exercise("ex13_grid_access", 6, () => {
  const grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]];
  return grid[1][2];
});

// =========================================================================== //
//  MAP & FILTER — build a new array (JS's comprehensions)                      //
// =========================================================================== //

// 14. map — transform every element ------------------------------------------
// GOAL: square each of [1,2,3] -> [1,4,9].
// HINT:  n * n
exercise("ex14_map", [1, 4, 9], () => {
  const nums = [1, 2, 3];
  return nums.map((n) => n**2);
});

// 15. filter — keep some elements --------------------------------------------
// GOAL: keep the evens of [1..6] -> [2,4,6].
// HINT:  n % 2 === 0
exercise("ex15_filter", [2, 4, 6], () => {
  const nums = [1, 2, 3, 4, 5, 6];
  return nums.filter((n) => n%2 ===0);
});

// =========================================================================== //
//  ITERATION HELPERS — entries (enumerate), zip-by-hand, reduce (max-by)       //
// =========================================================================== //

// 16. entries() — index AND value at once (JS's enumerate) ------------------
// GOAL: ["a","b","c"] -> ["0:a", "1:b", "2:c"].
// HINT:  `${i}:${ch}`   (a template literal; entries() yields [index, value])
exercise("ex16_entries", ["0:a", "1:b", "2:c"], () => {
  const items = ["a", "b", "c"];
  return [...items.entries()].map(([i, ch]) => `${i}:${ch}`);
});

// 17. ZIP-BY-HAND — JS has no zip; map one array, index into the other -------
// GOAL: names ["a","b"] + ages [1,2] -> ["a=1", "b=2"].
// HINT:  `${n}=${ages[i]}`
exercise("ex17_zip", ["a=1", "b=2"], () => {
  const names = ["a", "b"];
  const ages = [1, 2];
  return names.map((n, i) => `${n}=${ages[i]}`);
});

// 18. MAX-BY — JS has no max(key=); reduce, keeping the better one -----------
// GOAL: the longest of ["a","ccc","bb"] -> "ccc".
// HINT:  b.length > a.length ? b : a   (keep whichever is longer)
exercise("ex18_max_by", "ccc", () => {
  const words = ["a", "ccc", "bb"];
  return words.reduce((a, b) => a.length > b.length ? a : b);
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                 //
// =========================================================================== //
function eq(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
function run(): number {
  let passed = 0, todo = 0, failed = 0;
  console.log("\n  WORKSHEET 09b — TypeScript Arrays & Lookups\n  " + "─".repeat(48));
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
