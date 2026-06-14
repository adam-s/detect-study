/**
 * WORKSHEET 05b — Algorithm Patterns  (the 5 interview problems most likely to appear)
 * ====================================================================================
 *
 * The TWIN of 05a_algorithm_patterns.py — same five problems, same order, same expected
 * answers. Do one, then the other, and watch the idea change shape across the languages:
 *     dict / enumerate     ⇄  Record<> / Map / for-let-i
 *     s.isalnum()          ⇄  /[a-z0-9]/i.test(ch)
 *     s.lower()            ⇄  s.toLowerCase()
 *     not stack            ⇄  stack.length === 0
 *
 * THE FIVE  (canonical LeetCode problem in parentheses)
 * -----------------------------------------------------
 *   1. HASH MAP        — "have I seen the complement?"   (LeetCode #1  Two Sum)
 *   2. SLIDING WINDOW  — longest run under a constraint  (LeetCode #3  Longest Substring)
 *   3. TWO POINTERS    — converge from both ends         (LeetCode #125 Valid Palindrome)
 *   4. STACK           — most-recent-unmatched-thing     (LeetCode #20 Valid Parentheses)
 *   5. BFS / DFS GRID  — flood fill connected regions    (LeetCode #200 Number of Islands)
 *
 * Each solution is given WHOLE first (read it, retype it), then the SAME algorithm is
 * broken into small exercises below, each leaving exactly ONE blank.
 *
 * HOW TO USE THIS FILE
 * --------------------
 * Each exercise has exactly ONE blank: the token  ____  (four underscores).
 * Replace every  ____  with the code that makes the exercise's GOAL true.
 * The file ALWAYS runs — an unfilled  ____  is an undefined name the harness catches as TODO.
 *     ✓ PASS · … TODO · ✗ FAIL (got vs want shown)
 * For each problem, do the warm-ups first, then the *_full one that assembles them.
 *
 * HOW TO RUN IT  (no installs — Node 24 strips the types and runs it)
 * -------------------------------------------------------------------
 * From the repo root (/Users/adamsohn/Projects/detect-study):
 *
 *     node worksheets/05b_algorithm_patterns.ts
 *
 * Re-run after each blank. Goal: a green board (exit code 0). Watch your editor's red
 * squiggles too — on TypeScript, the types are a second scoreboard. State the BIG-O
 * out loud as you go; each problem notes it.
 *
 *
 * REFERENCE — the 5 whole solutions (study first, then rebuild from the blanks):
 *
 *   // 1. TWO SUM — O(n). Store value→index; check for the complement as you go.
 *   function twoSum(nums: number[], target: number): number[] {
 *     const seen = new Map<number, number>();
 *     for (let i = 0; i < nums.length; i++) {
 *       const n = nums[i];
 *       if (seen.has(target - n)) return [seen.get(target - n)!, i];
 *       seen.set(n, i);
 *     }
 *     return [];
 *   }
 *
 *   // 2. LONGEST SUBSTRING WITHOUT REPEATING — O(n). Grow window; on a repeat, jump start.
 *   function lengthOfLongestSubstring(s: string): number {
 *     const last: Record<string, number> = {};
 *     let start = 0, best = 0;
 *     for (let i = 0; i < s.length; i++) {
 *       const c = s[i];
 *       if (c in last && last[c] >= start) start = last[c] + 1;
 *       last[c] = i;
 *       best = Math.max(best, i - start + 1);
 *     }
 *     return best;
 *   }
 *
 *   // 3. VALID PALINDROME — O(n) time, O(1) space. Two pointers, skip non-alphanumerics.
 *   function isPalindrome(s: string): boolean {
 *     const alnum = (ch: string) => /[a-z0-9]/i.test(ch);
 *     let i = 0, j = s.length - 1;
 *     while (i < j) {
 *       while (i < j && !alnum(s[i])) i++;
 *       while (i < j && !alnum(s[j])) j--;
 *       if (s[i].toLowerCase() !== s[j].toLowerCase()) return false;
 *       i++; j--;
 *     }
 *     return true;
 *   }
 *
 *   // 4. VALID PARENTHESES — O(n). Push openers; each closer must match the stack top.
 *   function isValid(s: string): boolean {
 *     const pairs: Record<string, string> = { ')': '(', ']': '[', '}': '{' };
 *     const stack: string[] = [];
 *     for (const c of s) {
 *       if (c in pairs) {
 *         if (stack.length === 0 || stack.pop() !== pairs[c]) return false;
 *       } else {
 *         stack.push(c);
 *       }
 *     }
 *     return stack.length === 0;
 *   }
 *
 *   // 5. NUMBER OF ISLANDS — O(rows*cols). DFS flood-fill: sink each island you find.
 *   function numIslands(grid: string[][]): number {
 *     const rows = grid.length, cols = grid[0].length;
 *     function sink(r: number, c: number): void {
 *       if (r < 0 || c < 0 || r >= rows || c >= cols || grid[r][c] !== '1') return;
 *       grid[r][c] = '0';
 *       sink(r + 1, c); sink(r - 1, c); sink(r, c + 1); sink(r, c - 1);
 *     }
 *     let count = 0;
 *     for (let r = 0; r < rows; r++)
 *       for (let c = 0; c < cols; c++)
 *         if (grid[r][c] === '1') { count++; sink(r, c); }
 *     return count;
 *   }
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
//  PROBLEM 1 — TWO SUM  (hash map · "have I seen the complement?")             //
//  Pattern: trade space for time — a Map turns an O(n²) double-loop into O(n). //
//  Reference: LeetCode #1 Two Sum.                                            //
// =========================================================================== //

// 1. the COMPLEMENT — the partner n needs to reach the target ----------------
// GOAL: with target 10 and n 3, the number we're hunting for is 7.
// HINT:  target - n
ex('ex01_two_sum_complement', 7, () => {
  const target = 10, n = 3;
  return target - n;
});

// 2. the LOOKUP — a Map maps a value to the index where we saw it ------------
// GOAL: the complement 7 was seen at index 1.
// HINT:  complement       (use it as the Map key)
ex('ex02_two_sum_lookup', 1, () => {
  const seen = new Map<number, number>([[3, 0], [7, 1]]); // value -> index
  const target = 10, n = 3;
  const complement = target - n;
  return seen.get(complement);
});

// 3. twoSum FULL — one pass; return both indices when the partner is seen ----
// GOAL: 11 (index 2) + 15 (index 3) === 26 → [2, 3].  Blank the line that is the trick.
// HINT:  seen.get(target - n)      (the stored index of the complement)
ex('ex03_two_sum_full', [2, 3], () => {
  const nums = [2, 7, 11, 15], target = 26;
  const seen = new Map<number, number>(); // value -> index
  for (let i = 0; i < nums.length; i++) {
    const n = nums[i];
    if (seen.has(target - n)) return [seen.get(target - n), i];
    seen.set(n, i);
  }
  return [];
});

// =========================================================================== //
//  PROBLEM 2 — LONGEST SUBSTRING WITHOUT REPEATING  (sliding window)          //
//  Pattern: a window [start..i] that only grows from the right; on a repeat,  //
//  jump `start` past it instead of restarting. O(n).                          //
//  Reference: LeetCode #3 Longest Substring Without Repeating Characters.     //
// =========================================================================== //

// 4. WINDOW LENGTH — size of an inclusive window from start..i ---------------
// GOAL: a window covering indices 2..5 inclusive is 4 wide.
// HINT:  i - start + 1
ex('ex04_window_length', 4, () => {
  const start = 2, i = 5;
  return i - start + 1;
});

// 5. THE JUMP — on a repeat, move start to just past the old position --------
// GOAL: 'a' was last at index 3, so the window must restart at 4.
// HINT:  last[c] + 1
ex('ex05_window_jump', 4, () => {
  const last: Record<string, number> = { a: 3 }; // char -> last index seen
  const c = 'a';
  const start = last[c] + 1;
  return start;
});

// 6. longest substring FULL — keep the best width seen so far ----------------
// GOAL: "abcabcbb" → 3 (the window "abc").  Blank the best-so-far update.
// HINT:  Math.max(best, i - start + 1)
ex('ex06_longest_substring_full', 3, () => {
  const s = 'abcabcbb';
  const last: Record<string, number> = {};
  let start = 0, best = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c in last && last[c] >= start) start = last[c] + 1;
    last[c] = i;
    best = ____;
  }
  return best;
});

// =========================================================================== //
//  PROBLEM 3 — VALID PALINDROME  (two pointers converging from both ends)     //
//  Pattern: i from the left, j from the right; skip what doesn't count, then  //
//  compare and step inward. O(n) time, O(1) space.                            //
//  Reference: LeetCode #125 Valid Palindrome.                                 //
// =========================================================================== //

// 7. THE RIGHT POINTER — j starts on the LAST index --------------------------
// GOAL: for a length-5 string, j starts at 4.
// HINT:  s.length - 1
ex('ex07_two_pointer_init', 4, () => {
  const s = 'abcde';
  const j = ____;
  return j;
});

// 8. SKIP — advance i while the character isn't alphanumeric -----------------
// GOAL: from "  abc", skip the two spaces → i lands on 2.
// HINT:  !alnum(s[i])
ex('ex08_skip_non_alnum', 2, () => {
  const s = '  abc';
  const alnum = (ch: string) => /[a-z0-9]/i.test(ch);
  let i = 0;
  while (i < s.length && ____) i++;
  return i;
});

// 9. isPalindrome FULL — skip junk, compare case-folded ends -----------------
// GOAL: "A man, a plan, a canal: Panama" → true.  Blank the right-hand compare.
// HINT:  s[j].toLowerCase()
ex('ex09_is_palindrome_full', true, () => {
  const s = 'A man, a plan, a canal: Panama';
  const alnum = (ch: string) => /[a-z0-9]/i.test(ch);
  let i = 0, j = s.length - 1;
  while (i < j) {
    while (i < j && !alnum(s[i])) i++;
    while (i < j && !alnum(s[j])) j--;
    if (s[i].toLowerCase() !== ____) return false;
    i++;
    j--;
  }
  return true;
});

// =========================================================================== //
//  PROBLEM 4 — VALID PARENTHESES  (stack · most-recent-unmatched)             //
//  Pattern: push openers; on a closer, the top of the stack must be its       //
//  matching opener. Valid iff the stack ends empty. O(n).                     //
//  Reference: LeetCode #20 Valid Parentheses.                                 //
// =========================================================================== //

// 10. STACK — push appends, pop removes the most-recent ----------------------
// GOAL: push 1, push 2, pop the 2, then the next pop returns 1.
// HINT:  stack.pop()
ex('ex10_stack_lifo', 1, () => {
  const stack: number[] = [];
  stack.push(1);
  stack.push(2);
  stack.pop(); // discards the 2
  return ____;
});

// 11. THE PAIR TABLE — each closer maps to its opener ------------------------
// GOAL: the opener that matches ")" is "(".
// HINT:  ')'
ex('ex11_pair_table', '(', () => {
  const pairs: Record<string, string> = { ')': '(', ']': '[', '}': '{' };
  return pairs[____];
});

// 12. isValid FULL — top of stack must match each closer ---------------------
// GOAL: "([{}])" is balanced → true.  Blank the opener we require on top.
// HINT:  pairs[c]
ex('ex12_valid_parens_full', true, () => {
  const s = '([{}])';
  const pairs: Record<string, string> = { ')': '(', ']': '[', '}': '{' };
  const stack: string[] = [];
  for (const c of s) {
    if (c in pairs) {
      // c is a closer
      if (stack.length === 0 || stack.pop() !== ____) return false;
    } else {
      // c is an opener
      stack.push(c);
    }
  }
  return stack.length === 0;
});

// =========================================================================== //
//  PROBLEM 5 — NUMBER OF ISLANDS  (DFS flood-fill on a grid)                  //
//  Pattern: scan the grid; each time you hit unvisited land, count it and     //
//  "sink" its whole connected region so you never count it twice.            //
//  Reference: LeetCode #200 Number of Islands.                                //
// =========================================================================== //

// 13. IN BOUNDS — a cell is valid only inside the grid -----------------------
// GOAL: (r=1, c=2) is inside a 3×3 grid → true.  Blank the column half.
// HINT:  c >= 0 && c < cols
ex('ex13_in_bounds', true, () => {
  const rows = 3, cols = 3;
  const r = 1, c = 2;
  return r >= 0 && r < rows && ____;
});

// 14. SINK ONE CELL — mark visited land as water so we won't revisit it ------
// GOAL: turn the "1" into the visited marker "0".
// HINT:  '0'
ex('ex14_sink_one_cell', '0', () => {
  const grid = [['1']];
  grid[0][0] = ____;
  return grid[0][0];
});

// 15. numIslands FULL — count regions, flood-fill each in 4 directions -------
// GOAL: this grid has 3 islands.  Blank the 4th (leftward) recursive dig.
// HINT:  sink(r, c - 1)
ex('ex15_num_islands_full', 3, () => {
  const grid = [
    ['1', '1', '0', '0', '0'],
    ['1', '1', '0', '0', '0'],
    ['0', '0', '1', '0', '0'],
    ['0', '0', '0', '1', '1'],
  ];
  const rows = grid.length, cols = grid[0].length;
  function sink(r: number, c: number): void {
    if (r < 0 || c < 0 || r >= rows || c >= cols || grid[r][c] !== '1') return;
    grid[r][c] = '0'; // mark visited
    sink(r + 1, c); // down
    sink(r - 1, c); // up
    sink(r, c + 1); // right
    ____; // left
  }
  let count = 0;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (grid[r][c] === '1') {
        count++; // a new island
        sink(r, c); // erase the rest of it
      }
    }
  }
  return count;
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                  //
// =========================================================================== //
const show = (v: unknown): string => (v === undefined ? 'undefined' : JSON.stringify(v));

async function run(): Promise<number> {
  let passed = 0;
  let todo = 0;
  let failed = 0;
  console.log('\n  WORKSHEET 05b — Algorithm Patterns\n  ' + '─'.repeat(48));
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
