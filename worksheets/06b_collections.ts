/**
 * WORKSHEET 06b — Collections & Lookups  (Map · Set · counting · grouping · sorting)
 * ===================================================================================
 *
 * The data-structure muscle memory behind ~80% of easy/medium interview problems:
 * "have I seen this?", "how many of each?", "group these", "look this up fast".
 *
 * This is the TWIN of 06a_collections.py — same 18 exercises, same order, same
 * expected answers. Do the TS one FIRST (your stronger language), get it green, then
 * open 06a and rebuild the SAME idea in Python. The whole point is to feel the shape
 * stay the same while the words change:
 *
 *     new Map()      <->  {}  / dict()        map.get(k)     <->  d[k]
 *     new Set()      <->  set()               map.has(k)     <->  k in d
 *     obj counting   <->  collections.Counter arr.sort(cmp)  <->  sorted(key=, reverse=)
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
 *     npx tsx worksheets/06b_collections.ts
 *     # or:  deno run worksheets/06b_collections.ts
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
//  SET — membership & dedup  ("have I seen this?")                            //
// =========================================================================== //

// 1. BUILD a Set from an array (deduplicates) --------------------------------
// GOAL: the set of [1,1,2,3,3] has size 3.
// HINT:  new Set(nums)
exercise("ex01_set_from_array", 3, () => {
  const nums = [1, 1, 2, 3, 3];
  const s = new Set(nums);
  return s.size;
});

// 2. MEMBERSHIP — is x in the set? -------------------------------------------
// GOAL: 2 is present → true.
// HINT:  s.has(2)
exercise("ex02_set_has", true, () => {
  const s = new Set([1, 2, 3]);
  return s.has(2);
});

// 3. DEDUP an array via Set, back to an array --------------------------------
// GOAL: [1,1,2,3,3] -> [1,2,3].
// HINT:  [...new Set(nums)]      (spread a Set back into an array)
exercise("ex03_dedup", [1, 2, 3], () => {
  const nums = [1, 1, 2, 3, 3];
  return [... new Set(nums)];
});

// 4. FIRST DUPLICATE — the seen-set pattern ----------------------------------
// GOAL: first value that repeats in [2,4,3,4,2] is 4.
// HINT:  seen.has(n)
exercise("ex04_first_dup", 4, () => {
  const nums = [2, 4, 3, 4, 2];
  const seen = new Set<number>();
  for (const n of nums) {
    if (seen.has(n)) return n;
    seen.add(n);
  }
  return -1;
});

// =========================================================================== //
//  MAP — value -> something  ("look this up")                                 //
// =========================================================================== //

// 5. SET then GET ------------------------------------------------------------
// GOAL: store "a"->1, read it back -> 1.
// HINT:  m.get("a")
exercise("ex05_map_get", 1, () => {
  const m = new Map<string, number>();
  m.set("a", 1);
  return m.get("a");
});

// 6. GET-WITH-DEFAULT — count occurrences ------------------------------------
// GOAL: count letters of "aab" -> {a:2, b:1}; here return the count of "a".
// HINT:  (m.get(c) ?? 0) + 1      (?? gives 0 when the key is missing)
exercise("ex06_count_default", 2, () => {
  const m = new Map<string, number>();
  for (const c of "aab") {
    m.set(c, (m.get(c) ?? 0) + 1);
  }
  return m.get("a");
});

// 7. HAS — guard before you use a key ----------------------------------------
// GOAL: "x" is NOT in the map -> false.
// HINT:  m.has("x")
exercise("ex07_map_has", false, () => {
  const m = new Map([["a", 1]]);
  return m.has("x");
});

// =========================================================================== //
//  COUNTING & FREQUENCY  (the Counter pattern)                                //
// =========================================================================== //

// 8. FREQUENCY MAP — char -> count -------------------------------------------
// GOAL: "mississippi" has 4 of "s".
// HINT:  (freq.get(c) ?? 0) + 1
exercise("ex08_freq_map", 4, () => {
  const s = "mississippi";
  const freq = new Map<string, number>();
  for (const c of s) freq.set(c, (freq.get(c) ?? 0) + 1);
  return freq.get("s");
});

// 9. MOST COMMON — key with the largest count --------------------------------
// GOAL: most frequent char in "aabbbc" is "b".
// HINT:  count > best     (keep the key whenever its count beats the best so far)
exercise("ex09_most_common", "b", () => {
  const freq = new Map([["a", 2], ["b", 3], ["c", 1]]);
  let bestKey = "";
  let best = -1;
  for (const [key, count] of freq) {
    if (count > best) {
      best = count;
      bestKey = key;
    }
  }
  return bestKey;
});

// 10. ANAGRAM CHECK — same letters, any order --------------------------------
// GOAL: "listen" and "silent" are anagrams -> true.
// HINT:  [...s].sort().join("")     (sorted letters are equal iff anagram)
exercise("ex10_anagram", true, () => {
  const norm = (s: string) => [...s].sort().join("");
  return norm("listen") === norm("silent");
});

// =========================================================================== //
//  GROUPING  (bucket items by a key)                                          //
// =========================================================================== //

// 11. GROUP BY — split numbers into even/odd buckets -------------------------
// GOAL: {even:[2,4], odd:[1,3]}; return the even bucket.
// HINT:  n % 2 === 0 ? "even" : "odd"
exercise("ex11_group_by", [2, 4], () => {
  const nums = [1, 2, 3, 4];
  const groups = new Map<string, number[]>();
  for (const n of nums) {
    const key = (n % 2 === 0) ? 'even' : 'odd';
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(n);
  }
  return groups.get("even");
});

// 12. GROUP ANAGRAMS — key = sorted letters ----------------------------------
// GOAL: ["eat","tea","tan"] -> two groups; return how many groups.
// HINT:  [...w].sort().join("")     (same canonical key as ex10)
exercise("ex12_group_anagrams", 2, () => {
  const words = ["eat", "tea", "tan"];
  const groups = new Map<string, string[]>();
  for (const w of words) {
    const key = [...w].sort().join("");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(w);
  }
  return groups.size;
});

// =========================================================================== //
//  SORTING  (the part everyone forgets under pressure)                        //
// =========================================================================== //

// 13. SORT NUMBERS — the gotcha: default sort is LEXICOGRAPHIC ----------------
// GOAL: [10,2,1] -> [1,2,10]  (NOT [1,10,2]).
// HINT:  (a, b) => a - b      (numeric comparator: negative means a comes first)
exercise("ex13_sort_numbers", [1, 2, 10], () => {
  const nums = [10, 2, 1];
  return [...nums].sort((a,b) => a -b);
});

// 14. SORT DESCENDING --------------------------------------------------------
// GOAL: [1,3,2] -> [3,2,1].
// HINT:  (a, b) => b - a      (flip the subtraction)
exercise("ex14_sort_desc", [3, 2, 1], () => {
  const nums = [1, 3, 2];
  return [...nums].sort((a,b) => b - a);
});

// 15. SORT BY KEY — order words by length ------------------------------------
// GOAL: ["ccc","a","bb"] -> ["a","bb","ccc"].
// HINT:  a.length - b.length
exercise("ex15_sort_by_len", ["a", "bb", "ccc"], () => {
  const words = ["ccc", "a", "bb"];
  return [...words].sort((a, b) => a.length - b.length);
});

// 16. TOP-K — the k largest, descending --------------------------------------
// GOAL: top 2 of [5,1,4,2,3] -> [5,4].
// HINT:  [...nums].sort((a, b) => b - a).slice(0, k)   (sort desc, take first k)
exercise("ex16_top_k", [5, 4], () => {
  const nums = [5, 1, 4, 2, 3];
  const k = 2;
  return [...nums].sort((a,b) => b-a).slice(0,k);
});

// =========================================================================== //
//  ARRAY <-> OBJECT (entries / fromEntries)                                   //
// =========================================================================== //

// 17. OBJECT ENTRIES — iterate key/value pairs -------------------------------
// GOAL: sum the values of {a:1,b:2,c:3} -> 6.
// HINT:  Object.values(obj)      (then reduce/sum)
exercise("ex17_object_values", 6, () => {
  const obj = { a: 1, b: 2, c: 3 };
  return Object.values(obj).reduce((acc, v) => acc + v, 0);
});

// 18. INVERT a map — swap keys and values ------------------------------------
// GOAL: {a:1,b:2} -> look up value 2 to get back "b".
// HINT:  [v, k]      (emit value-then-key pairs, then build a Map from them)
exercise("ex18_invert", "b", () => {
  const obj = { a: 1, b: 2 };
  const inverted = new Map(Object.entries(obj).map(([k, v]) => [v, k]));
  return inverted.get(2);
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                 //
// =========================================================================== //
function eq(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
function run(): number {
  let passed = 0, todo = 0, failed = 0;
  console.log("\n  WORKSHEET 06b — Collections & Lookups\n  " + "─".repeat(48));
  for (const { name, fn, expected } of EXERCISES) {
    let got: unknown;
    try {
      got = fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes("____")) {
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
      console.log(`  ✗  ${name.padEnd(24)} FAIL  got ${JSON.stringify(got)}, want ${JSON.stringify(expected)}`);
    }
  }
  console.log("  " + "─".repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

process.exit(run());
