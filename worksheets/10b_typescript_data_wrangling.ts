/**
 * WORKSHEET 10b — TypeScript Data Wrangling  (JSON · counting · text · flat/reduce)
 * =================================================================================
 *
 * The TWIN of 10a_python_data_wrangling.py — same 20 exercises, same order, same
 * expected answers. Both are reverse-engineered from a REAL repo pipeline file,
 * sound-diagnostics/pipeline/fusion.py (line refs are in the Python twin). Do one,
 * then the other, and feel where TS makes you work harder than Python:
 *
 *     py  json.loads / json.dumps   <->  ts  JSON.parse / JSON.stringify
 *     py  Counter(xs)               <->  ts  reduce into a {} freq map (no Counter)
 *     py  c.most_common(1)          <->  ts  Object.entries(freq).sort(...)[0]
 *     py  Counter(s for r in.. )    <->  ts  arr.flatMap(...) then count
 *     py  "sep".join(list)          <->  ts  list.join("sep")   (receiver flips!)
 *     py  out.rindex("]")           <->  ts  out.lastIndexOf("]")
 *     py  f"{x:.0f}"                <->  ts  x.toFixed(0)
 *     py  isinstance(v, str)        <->  ts  typeof v === "string"
 *     py  chain.from_iterable       <->  ts  arr.flat()
 *     py  accumulate                <->  ts  map with a running closure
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
 *     npx tsx worksheets/10b_typescript_data_wrangling.ts
 *     # or:  deno run worksheets/10b_typescript_data_wrangling.ts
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
//  JSON — parse, stringify, round-trip, JSONL                                 //
// =========================================================================== //

// 1. JSON.parse — string -> object, then read a field ------------------------
// GOAL: pull the cause out of a JSON string -> "cv joint".
// HINT:  "cause"
exercise("ex01_json_parse", "cv joint", () => {
  const s = '{"cause": "cv joint", "confidence": 0.8}';
  return JSON.parse(s)["cause"];
});

// 2. JSON.stringify -> JSON.parse — a round-trip returns an equal object -----
// GOAL: stringify then parse gives back the same object -> true.
// HINT:  JSON.stringify(obj)
exercise("ex02_json_roundtrip", true, () => {
  const obj = { cause: "cv joint", confidence: 0.8 };
  const restored = JSON.parse(JSON.stringify(obj));
  return JSON.stringify(restored) === JSON.stringify(obj);
});

// 3. JSONL — one JSON object per line; parse each, then aggregate ------------
// GOAL: total the confidences across two records -> 1.2.
// HINT:  "confidence"
exercise("ex03_jsonl_sum", 1.2, () => {
  const lines = ['{"confidence": 0.5}', '{"confidence": 0.7}'];
  const recs = lines.map((l) => JSON.parse(l));
  const sum = recs.reduce((a, r) => a + r[____], 0);
  return Math.round(sum * 10) / 10;
});

// =========================================================================== //
//  OBJECT reads with fallbacks (?? is TS's .get-with-default)                  //
// =========================================================================== //

// 4. ?? — read a key that might be missing, with a fallback ------------------
// GOAL: a missing key returns the fallback "?" instead of undefined.
// HINT:  "?"
exercise("ex04_get_default", "?", () => {
  const r: Record<string, string> = { l1: "growl" };
  return r["missing"] ?? "?";
});

// 5. `value ?? {}` — turn null/missing into a safe empty object --------------
// GOAL: cyclic is null, so fall back to {} and the nested read -> "none".
// HINT:  {}
exercise("ex05_get_or_empty", "none", () => {
  const r: { cyclic: null | Record<string, string> } = { cyclic: null };
  const c = r.cyclic ?? {};
  return c["pulse_hz"] ?? "none";
});

// =========================================================================== //
//  COUNTING — JS has no Counter; build a freq map, then rank                   //
// =========================================================================== //

// 6. FREQ MAP — tally how often each value appears (Counter by hand) ---------
// GOAL: {fault:3, normal:1, nonauto:1}.
// HINT:  1              ((freq[k] ?? 0) + 1 — the increment)
exercise("ex06_freq_map", { fault: 3, normal: 1, nonauto: 1 }, () => {
  const kinds = ["fault", "fault", "normal", "nonauto", "fault"];
  const freq: Record<string, number> = {};
  for (const k of kinds) freq[k] = (freq[k] ?? 0) + 1;
  return freq;
});

const freq = { "a": 1 }
Object.entries(freq).sort((a, b) => b[1] - a[1])[0]

// 7. TOP ENTRY — sort entries by count desc, take the first -----------------
// GOAL: the single most frequent entry -> ["cv joint", 3].
// HINT:  0              (after sorting descending, index 0 is the winner)
exercise("ex07_most_common", ["cv joint", 3], () => {
  const freq: Record<string, number> = { "cv joint": 3, "wheel bearing": 2 };
  return Object.entries(freq).sort((a, b) => b[1] - a[1])[0];
});

// 8. FLATTEN-AND-COUNT — flatMap melts the nested arrays, then tally ---------
// GOAL: tally every support tag across records -> {audio:2, overlay:1}.
// HINT:  r.support     (flatMap returns each record's support array, flattened)
exercise("ex08_flatten_count", { audio: 2, overlay: 1 }, () => {
  const recs = [{ support: ["audio", "overlay"] }, { support: ["audio"] }, { support: [] as string[] }];
  const all = recs.flatMap((r) => r.support);
  const freq: Record<string, number> = {};
  for (const s of all) freq[s] = (freq[s] ?? 0) + 1;
  return freq;
});

// =========================================================================== //
//  TEXT — slice, extract, replace, join, split, format                         //
// =========================================================================== //

// 9. TRUNCATE — keep the first N characters ----------------------------------
// GOAL: first 4 chars of "abcdefghij" -> "abcd".
// HINT:  4              (slice(0, 4); Python's s[:4])
exercise("ex09_truncate", "abcd", () => {
  const s = "abcdefghij";
  return s.slice(0, 4);
});

// 10. EXTRACT — carve out the [...] substring (first '[' to LAST ']') --------
// GOAL: "noise [1,2,3] trailing" -> "[1,2,3]".
// HINT:  end + 1        (slice's end is exclusive; lastIndexOf = Python rindex)
exercise("ex10_extract_substring", "[1,2,3]", () => {
  const out = "noise [1,2,3] trailing";
  const start = out.indexOf("[");
  const end = out.lastIndexOf("]");
  return out.slice(start, end + 1);
});

// 11. replace — swap a filename suffix ---------------------------------------
// GOAL: "data/corpus.jsonl" -> "data/corpus.fused.jsonl".
// HINT:  ".fused.jsonl"
exercise("ex11_replace", "data/corpus.fused.jsonl", () => {
  const path = "data/corpus.jsonl";
  return path.replace(".jsonl", ".fused.jsonl");
});

// 12. join — glue an array into one string (note: receiver is the ARRAY) -----
// GOAL: ["a","b","c"] -> "a\nb\nc".
// HINT:  "\n"           (TS: rows.join("\n"); Python flips it: "\n".join(rows))
exercise("ex12_join", "a\nb\nc", () => {
  const rows = ["a", "b", "c"];
  return rows.join("\n");
});

// 13. split — break a string into an array -----------------------------------
// GOAL: "a,b,c,d" -> 4 pieces.
// HINT:  ","
exercise("ex13_split", 4, () => {
  const blob = "a,b,c,d";
  return blob.split(',').length;
});

// 14. toFixed — fixed-point with 0 decimals (TS's f"{x:.0f}") ----------------
// GOAL: 2 of 8 as a whole-number percent -> "25".
// HINT:  0              ((100*2/8).toFixed(0))
exercise("ex14_to_fixed", "25", () => {
  const nh = 2, total = 8;
  return (100 * nh / total).toFixed(0);
});

// =========================================================================== //
//  ARRAYS — batch, filter-by-field, key-by, type-guard                         //
// =========================================================================== //

// 15. CHUNK — slice an array into fixed-size batches -------------------------
// GOAL: [1,2,3,4,5] in batches of 2 -> [[1,2],[3,4],[5]].
// HINT:  n              (advance the loop by the batch size)
exercise("ex15_chunk", [[1, 2], [3, 4], [5]], () => {
  const items = [1, 2, 3, 4, 5];
  const n = 2;
  const out: number[][] = [];
  for (let k = 0; k < items.length; k += n) out.push(items.slice(k, k + n));
  return out;
});

// 16. FILTER BY FIELD — keep records where a flag is falsy ------------------
// GOAL: ids of records not yet done -> ["b", "c"].
// HINT:  "done"
exercise("ex16_filter_field", ["b", "c"], () => {
  const recs = [{ id: "a", done: true }, { id: "b", done: false }, { id: "c", done: false }];
  recs.filter((r) => !r["done"]).map((r) => r.id)
  return recs.filter((r) => !r["done"]).map((r) => r.id);
});

// 17. KEY-BY — build a lookup object keyed by one field ----------------------
// GOAL: index results by their "i" field, then read i=1's value -> "b".
// HINT:  "i"
exercise("ex17_key_by", "b", () => {
  const results = [{ i: 0, v: "a" }, { i: 1, v: "b" }];
  const byI: Record<number, { i: number; v: string }> = {};
  for (const o of results) byI[o["i"]] = o;
  return byI[1].v;
});

// 18. typeof — guard before a string-only operation -------------------------
// GOAL: slice only when it's a string -> "hel".
// HINT:  "string"      (typeof v === "string" is TS's isinstance(v, str))
exercise("ex18_typeof", "hel", () => {
  const v: unknown = "hello";
  return typeof v === "string" ? (v as string).slice(0, 3) : v;
});

// =========================================================================== //
//  FLATTEN & SCAN — flat() (chain), running totals (accumulate)                //
// =========================================================================== //

// 19. flat — flatten a list of lists one level (Python's chain) -------------
// GOAL: [[1,2],[3],[4,5]] -> [1,2,3,4,5].
// HINT:  1              (flat(1) flattens a single level)
exercise("ex19_flat", [1, 2, 3, 4, 5], () => {
  const groups = [[1, 2], [3], [4, 5]];
  return groups.flat(1);
});

// 20. RUNNING TOTALS — map with a closure (Python's accumulate) -------------
// GOAL: [1,2,3,4] -> [1,3,6,10]  (each is the sum so far).
// HINT:  n              (sum += n, returning the new running total each step)
exercise("ex20_running_total", [1, 3, 6, 10], () => {
  const nums = [1, 2, 3, 4];
  let sum = 0;
  return nums.map((n) => (sum += n));
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                 //
// =========================================================================== //
function eq(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
function run(): number {
  let passed = 0, todo = 0, failed = 0;
  console.log("\n  WORKSHEET 10b — TypeScript Data Wrangling\n  " + "─".repeat(48));
  for (const { name, fn, expected } of EXERCISES) {
    let got: unknown;
    try {
      got = fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes("____")) {
        todo++;
        console.log(`  …  ${name.padEnd(30)} TODO  (still a ____ to fill)`);
        continue;
      }
      failed++;
      console.log(`  ✗  ${name.padEnd(30)} FAIL  (${msg})`);
      continue;
    }
    if (eq(got, expected)) {
      passed++;
      console.log(`  ✓  ${name.padEnd(30)} PASS`);
    } else {
      failed++;
      console.log(`  ✗  ${name.padEnd(30)} FAIL  got ${JSON.stringify(got)}, want ${JSON.stringify(expected)}`);
    }
  }
  console.log("  " + "─".repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

process.exit(run());
