#!/usr/bin/env python3
"""
WORKSHEET 05a — Algorithm Patterns  (the 5 interview problems most likely to appear)
====================================================================================

Five patterns cover the large majority of easy/medium coding-interview questions.
This worksheet drills exactly those five, in Python. Its TWIN is 05b_algorithm_patterns.ts —
same five problems, same order, same expected answers, so you can feel the idea change
shape between Python and TypeScript.

THE FIVE  (canonical LeetCode problem in parentheses)
-----------------------------------------------------
  1. HASH MAP        — "have I seen the complement?"   (LeetCode #1  Two Sum)
  2. SLIDING WINDOW  — longest run under a constraint  (LeetCode #3  Longest Substring)
  3. TWO POINTERS    — converge from both ends         (LeetCode #125 Valid Palindrome)
  4. STACK           — most-recent-unmatched-thing     (LeetCode #20 Valid Parentheses)
  5. BFS / DFS GRID  — flood fill connected regions    (LeetCode #200 Number of Islands)

Each solution is given WHOLE first (read it, retype it — that re-fires recall), then the
SAME algorithm is broken into small exercises below, each leaving exactly ONE blank.

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  with the code that makes the exercise's GOAL true.
An unfilled  ____  raises NameError, caught and shown as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

For each problem, do the small warm-up exercises first, then the *_full one that
assembles them into the real solution. The *_full blank is the single line that
*is* the trick — if you can fill it cold, you own the pattern.

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/05a_algorithm_patterns.py
    # or:  uv run worksheets/05a_algorithm_patterns.py

Re-run after each blank. Goal: a green board (exit code 0). Pure standard library.

State the BIG-O out loud as you go — interviewers ask every time. Each problem notes it.


# =========================================================================== #
#  REFERENCE — the 5 whole solutions (study these first, then fill the blanks) #
# =========================================================================== #
# Nothing here is an exercise; it's the spelled-out version of every pattern
# below. Read it, then close it and rebuild it from the blanks further down.
#
# 1. TWO SUM — O(n) time, O(n) space. One pass; store value→index as you go.
#    def two_sum(nums, target):
#        seen = {}                         # value -> index
#        for i, n in enumerate(nums):
#            if target - n in seen:        # complement already seen?
#                return [seen[target - n], i]
#            seen[n] = i
#        return []
#
# 2. LONGEST SUBSTRING WITHOUT REPEATING — O(n) time, O(k) space.
#    Window [start..i]; when a repeat falls inside it, jump start past the repeat.
#    def length_of_longest_substring(s):
#        last, start, best = {}, 0, 0      # char -> last index seen
#        for i, c in enumerate(s):
#            if c in last and last[c] >= start:
#                start = last[c] + 1
#            last[c] = i
#            best = max(best, i - start + 1)
#        return best
#
# 3. VALID PALINDROME — O(n) time, O(1) space. Two pointers, skip non-alphanumerics.
#    def is_palindrome(s):
#        i, j = 0, len(s) - 1
#        while i < j:
#            while i < j and not s[i].isalnum(): i += 1
#            while i < j and not s[j].isalnum(): j -= 1
#            if s[i].lower() != s[j].lower():
#                return False
#            i, j = i + 1, j - 1
#        return True
#
# 4. VALID PARENTHESES — O(n) time, O(n) space. Push openers, match closers off a stack.
#    def is_valid(s):
#        pairs = {")": "(", "]": "[", "}": "{"}
#        stack = []
#        for c in s:
#            if c in pairs:
#                if not stack or stack.pop() != pairs[c]:
#                    return False
#            else:
#                stack.append(c)
#        return not stack
#
# 5. NUMBER OF ISLANDS — O(rows*cols) time. DFS flood-fill: sink each island you find.
#    def num_islands(grid):
#        rows, cols = len(grid), len(grid[0])
#        def sink(r, c):
#            if r < 0 or c < 0 or r >= rows or c >= cols or grid[r][c] != "1":
#                return
#            grid[r][c] = "0"
#            sink(r + 1, c); sink(r - 1, c); sink(r, c + 1); sink(r, c - 1)
#        count = 0
#        for r in range(rows):
#            for c in range(cols):
#                if grid[r][c] == "1":
#                    count += 1
#                    sink(r, c)
#        return count
"""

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
#  PROBLEM 1 — TWO SUM  (hash map · "have I seen the complement?")             #
#  Pattern: trade space for time — a dict turns an O(n²) double-loop into O(n).#
#  Reference: LeetCode #1 Two Sum.                                             #
# =========================================================================== #

# 1. the COMPLEMENT — the partner n needs to reach the target ----------------
# GOAL: with target 10 and n 3, the number we're hunting for is 7.
# HINT:  target - n
@exercise(expected=7)
def ex01_two_sum_complement():
    target, n = 10, 3
    return target - n


# 2. the LOOKUP — a dict maps a value to the index where we saw it -----------
# GOAL: the complement 7 was seen at index 1.
# HINT:  complement       (use it as the dict key)
@exercise(expected=1)
def ex02_two_sum_lookup():
    seen = {3: 0, 7: 1}     # value -> index
    target, n = 10, 3
    complement = target - n
    return seen[____]


# 3. two_sum FULL — one pass; return both indices when the partner is seen ---
# GOAL: 11 (index 2) + 15 (index 3) == 26 → [2, 3].  Blank the line that is the trick.
# HINT:  seen[target - n]      (the stored index of the complement)
@exercise(expected=[2, 3])
def ex03_two_sum_full():
    nums, target = [2, 7, 11, 15], 26
    seen = {}               # value -> index
    for i, n in enumerate(nums):
        if target - n in seen:
            return [____, i]
        seen[n] = i
    return []


# =========================================================================== #
#  PROBLEM 2 — LONGEST SUBSTRING WITHOUT REPEATING  (sliding window)          #
#  Pattern: a window [start..i] that only ever grows from the right; on a     #
#  repeat, jump `start` forward instead of restarting. O(n).                   #
#  Reference: LeetCode #3 Longest Substring Without Repeating Characters.      #
# =========================================================================== #

# 4. WINDOW LENGTH — size of an inclusive window from start..i ---------------
# GOAL: a window covering indices 2..5 inclusive is 4 wide.
# HINT:  i - start + 1
@exercise(expected=4)
def ex04_window_length():
    start, i = 2, 5
    return ____


# 5. THE JUMP — on a repeat, move start to just past the old position --------
# GOAL: 'a' was last at index 3, so the window must restart at 4.
# HINT:  last[c] + 1
@exercise(expected=4)
def ex05_window_jump():
    last = {"a": 3}         # char -> last index seen
    c = "a"
    start = ____
    return start


# 6. longest substring FULL — keep the best width seen so far ----------------
# GOAL: "abcabcbb" → 3 (the window "abc").  Blank the best-so-far update.
# HINT:  max(best, i - start + 1)
@exercise(expected=3)
def ex06_longest_substring_full():
    s = "abcabcbb"
    last, start, best = {}, 0, 0
    for i, c in enumerate(s):
        if c in last and last[c] >= start:
            start = last[c] + 1
        last[c] = i
        best = ____
    return best

# =========================================================================== #
#  PROBLEM 3 — VALID PALINDROME  (two pointers converging from both ends)     #
#  Pattern: i from the left, j from the right; skip what doesn't count, then  #
#  compare and step inward. O(n) time, O(1) space.                            #
#  Reference: LeetCode #125 Valid Palindrome.                                 #
# =========================================================================== #

# 7. THE RIGHT POINTER — j starts on the LAST index --------------------------
# GOAL: for a length-5 string, j starts at 4.
# HINT:  len(s) - 1
@exercise(expected=4)
def ex07_two_pointer_init():
    s = "abcde"
    i, j = 0, ____
    return j


# 8. SKIP — advance i while the character isn't alphanumeric -----------------
# GOAL: from "  abc", skip the two spaces → i lands on 2.
# HINT:  not s[i].isalnum()
@exercise(expected=2)
def ex08_skip_non_alnum():
    s = "  abc"
    i = 0
    while i < len(s) and ____:
        i += 1
    return i


# 9. is_palindrome FULL — skip junk, compare case-folded ends ----------------
# GOAL: "A man, a plan, a canal: Panama" → True.  Blank the right-hand compare.
# HINT:  s[j].lower()
@exercise(expected=True)
def ex09_is_palindrome_full():
    s = "A man, a plan, a canal: Panama"
    i, j = 0, len(s) - 1
    while i < j:
        while i < j and not s[i].isalnum():
            i += 1
        while i < j and not s[j].isalnum():
            j -= 1
        if s[i].lower() != ____:
            return False
        i, j = i + 1, j - 1
    return True


# =========================================================================== #
#  PROBLEM 4 — VALID PARENTHESES  (stack · most-recent-unmatched)             #
#  Pattern: push openers; on a closer, the top of the stack must be its       #
#  matching opener. Valid iff the stack ends empty. O(n).                     #
#  Reference: LeetCode #20 Valid Parentheses.                                 #
# =========================================================================== #

# 10. STACK — append pushes, pop removes the most-recent ---------------------
# GOAL: push 1, push 2, pop the 2, then the next pop returns 1.
# HINT:  stack.pop()
@exercise(expected=1)
def ex10_stack_lifo():
    stack = []
    stack.append(1)
    stack.append(2)
    stack.pop()             # discards the 2
    return ____


# 11. THE PAIR TABLE — each closer maps to its opener ------------------------
# GOAL: the opener that matches ")" is "(".
# HINT:  ")"
@exercise(expected="(")
def ex11_pair_table():
    pairs = {")": "(", "]": "[", "}": "{"}
    return pairs[____]


# 12. is_valid FULL — top of stack must match each closer --------------------
# GOAL: "([{}])" is balanced → True.  Blank the opener we require on top.
# HINT:  pairs[c]
@exercise(expected=True)
def ex12_valid_parens_full():
    s = "([{}])"
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in s:
        if c in pairs:                       # c is a closer
            if not stack or stack.pop() != ____:
                return False
        else:                                # c is an opener
            stack.append(c)
    return not stack


# =========================================================================== #
#  PROBLEM 5 — NUMBER OF ISLANDS  (DFS flood-fill on a grid)                  #
#  Pattern: scan the grid; each time you hit unvisited land, count it and     #
#  "sink" its whole connected region so you never count it twice. O(rows*cols)#
#  Reference: LeetCode #200 Number of Islands.                                #
# =========================================================================== #

# 13. IN BOUNDS — a cell is valid only inside the grid -----------------------
# GOAL: (r=1, c=2) is inside a 3×3 grid → True.  Blank the column half.
# HINT:  0 <= c < cols
@exercise(expected=True)
def ex13_in_bounds():
    rows, cols = 3, 3
    r, c = 1, 2
    return 0 <= r < rows and ____


# 14. SINK ONE CELL — mark visited land as water so we won't revisit it ------
# GOAL: turn the "1" into the visited marker "0".
# HINT:  "0"
@exercise(expected="0")
def ex14_sink_one_cell():
    grid = [["1"]]
    grid[0][0] = ____
    return grid[0][0]


# 15. num_islands FULL — count regions, flood-fill each in 4 directions ------
# GOAL: this grid has 3 islands.  Blank the 4th (leftward) recursive dig.
# HINT:  sink(r, c - 1)
@exercise(expected=3)
def ex15_num_islands_full():
    grid = [
        ["1", "1", "0", "0", "0"],
        ["1", "1", "0", "0", "0"],
        ["0", "0", "1", "0", "0"],
        ["0", "0", "0", "1", "1"],
    ]
    rows, cols = len(grid), len(grid[0])

    def sink(r, c):
        if r < 0 or c < 0 or r >= rows or c >= cols or grid[r][c] != "1":
            return
        grid[r][c] = "0"                     # mark visited
        sink(r + 1, c)                       # down
        sink(r - 1, c)                       # up
        sink(r, c + 1)                       # right
        ____                                 # left
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1":
                count += 1                   # a new island
                sink(r, c)                   # erase the rest of it
    return count


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 05a — Algorithm Patterns\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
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
