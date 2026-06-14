#!/usr/bin/env python3
"""
WORKSHEET 07a — Classes & Types  (class · dataclass · linked list · tree · type hints)
=====================================================================================

Objects and types — your self-flagged weak spot, and where interviews keep the two
structures they love most: the LINKED-LIST node and the TREE node. Get these into your
fingers and "reverse a linked list" / "max depth of a tree" stop being scary.

This is the TWIN of 07b_classes_types.ts — same 18 exercises, same order, same expected
answers. Do the TS one FIRST (your stronger language), then rebuild the SAME idea here.
The shape stays the same; only the words change:

    class C { constructor(){} }   ->  class C:  def __init__(self): ...
    this.x                        ->  self.x
    new C(...)                    ->  C(...)          (no `new`)
    interface Point {x:number}    ->  @dataclass / class Point:  x: int
    extends Base                  ->  class Child(Base):
    function f<T>(x: T): T        ->  def f(x: T) -> T:   (TypeVar T)

HOW TO USE THIS FILE
--------------------
Each exercise has exactly ONE blank: the token  ____  (four underscores).
Replace every  ____  so the exercise's GOAL becomes true. Read GOAL + HINT, then
write it from memory. The file ALWAYS runs; an unfilled  ____  is reported as TODO:
    ✓ PASS · … TODO · ✗ FAIL (got vs want shown)

HOW TO RUN IT
-------------
From the repo root (/Users/adamsohn/Projects/detect-study):

    python3 worksheets/07a_classes_types.py
    # or:  uv run worksheets/07a_classes_types.py

Re-run after each blank. Goal: a green board (exit code 0). Standard library only.
"""
from dataclasses import dataclass
from typing import Optional, TypeVar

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
#  THE BASICS — __init__, self, methods                                       #
# =========================================================================== #

# 1. A CLASS WITH A METHOD — area of a rectangle -----------------------------
# GOAL: Rectangle(3, 4).area() -> 12.
# HINT:  self.w * self.h     (a method reads its own fields through self)
@exercise(expected=12)
def ex01_class_method():
    class Rectangle:
        def __init__(self, w, h):
            self.w = w
            self.h = h

        def area(self):
            return self.w * self.h 
    return Rectangle(3, 4).area()


# 2. STORE A FIELD — __init__ saves the argument on self ---------------------
# GOAL: Dog("Rex").name -> "Rex".
# HINT:  name            (assign the parameter to self.name)
@exercise(expected="Rex")
def ex02_store_field():
    class Dog:
        def __init__(self, name):
            self.name = name
    return Dog("Rex").name


# 3. MUTATING METHOD — a counter that increments itself ----------------------
# GOAL: after two inc() calls, count is 2.
# HINT:  self.count     (the thing being incremented)
@exercise(expected=2)
def ex03_mutating_method():
    class Counter:
        def __init__(self):
            self.count = 0

        def inc(self):
            ____ += 1
    c = Counter()
    c.inc()
    c.inc()
    return c.count


# 4. DEFAULT FIELD — a constructor argument with a default -------------------
# GOAL: Config() with no args has debug == False.
# HINT:  False          (the default value of the debug parameter)
@exercise(expected=False)
def ex04_default_field():
    class Config:
        def __init__(self, debug=____):
            self.debug = debug
    return Config().debug


# =========================================================================== #
#  DATACLASS, REPR, CLASSMETHOD, PROPERTY                                      #
# =========================================================================== #

# 5. DATACLASS — free __init__ AND value equality ----------------------------
# GOAL: two Points with the same fields are equal -> True.
# HINT:  dataclass      (the decorator that auto-writes __init__ and __eq__)
@exercise(expected=True)
def ex05_dataclass():
    @dataclass
    class Point:
        x: int
        y: int
    return Point(1, 2) == Point(1, 2)


# 6. __repr__ — how an object prints itself ----------------------------------
# GOAL: repr(Point(1, 2)) -> "Point(1, 2)".
# HINT:  f"Point({self.x}, {self.y})"   (an f-string, like a TS template literal)
@exercise(expected="Point(1, 2)")
def ex06_repr():
    class Point:
        def __init__(self, x, y):
            self.x, self.y = x, y

        def __repr__(self):
            return ____
    return repr(Point(1, 2))


# 7. CLASSMETHOD — an alternate constructor ----------------------------------
# GOAL: Temp.from_fahrenheit(212).celsius -> 100.0.
# HINT:  cls            (a classmethod builds an instance via cls(...))
@exercise(expected=100.0)
def ex07_classmethod():
    class Temp:
        def __init__(self, celsius):
            self.celsius = celsius

        @classmethod
        def from_fahrenheit(cls, f):
            return ____((f - 32) * 5 / 9)
    return Temp.from_fahrenheit(212).celsius


# 8. @property — a computed field you read WITHOUT parentheses ----------------
# GOAL: Circle(5).diameter -> 10  (note: no () after diameter).
# HINT:  self.r * 2
@exercise(expected=10)
def ex08_property():
    class Circle:
        def __init__(self, r):
            self.r = r

        @property
        def diameter(self):
            return ____
    return Circle(5).diameter


# =========================================================================== #
#  INHERITANCE                                                                 #
# =========================================================================== #

# 9. SUBCLASS + OVERRIDE — Dog is an Animal that speaks differently ----------
# GOAL: Dog().speak() -> "woof".
# HINT:  Animal         (class Dog(Animal): ... = "Dog extends Animal")
@exercise(expected="woof")
def ex09_inheritance():
    class Animal:
        def speak(self):
            return "..."

    class Dog(____):
        def speak(self):
            return "woof"
    return Dog().speak()


# 10. super() — call the parent constructor ----------------------------------
# GOAL: Child("Sam").name -> "Sam" (name is set by the parent's __init__).
# HINT:  super          (super().__init__(name) runs Base.__init__)
@exercise(expected="Sam")
def ex10_super():
    class Base:
        def __init__(self, name):
            self.name = name

    class Child(Base):
        def __init__(self, name):
            ____.__init__(name)
            self.greeting = "hi"
    return Child("Sam").name


# =========================================================================== #
#  LINKED LIST  (the #1 structure interviews build by hand)                   #
# =========================================================================== #

class ListNode:
    """A singly-linked list node: a value plus a pointer to the next node."""
    def __init__(self, val, next=None):
        self.val = val
        self.next = next


# 11. TRAVERSE — walk a list, collecting values ------------------------------
# GOAL: 1 -> 2 -> 3 collected into [1, 2, 3].
# HINT:  node.next      (advance the pointer to the next node)
@exercise(expected=[1, 2, 3])
def ex11_traverse():
    head = ListNode(1, ListNode(2, ListNode(3)))
    out = []
    node = head
    while node:
        out.append(node.val)
        node = ____
    return out


# 12. REVERSE — the classic. Flip each .next to point backward ---------------
# GOAL: 1 -> 2 -> 3 reversed, read back as [3, 2, 1].
# HINT:  prev           (point the current node's .next at the node behind it)
@exercise(expected=[3, 2, 1])
def ex12_reverse_list():
    head = ListNode(1, ListNode(2, ListNode(3)))
    prev = None
    node = head
    while node:
        nxt = node.next      # remember where we were going
        node.next = ____     # THE TRICK: bend the arrow backward
        prev = node          # prev creeps forward
        node = nxt           # so does node
    out, p = [], prev        # prev is the new head
    while p:
        out.append(p.val)
        p = p.next
    return out


# =========================================================================== #
#  BINARY TREE  (recursion's natural home)                                    #
# =========================================================================== #

class TreeNode:
    """A binary tree node: a value plus left and right child pointers."""
    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


# 13. SUM A TREE — recurse into both children --------------------------------
# GOAL: sum of (1, left=2, right=3) -> 6.
# HINT:  node.val + total(node.left) + total(node.right)
@exercise(expected=6)
def ex13_tree_sum():
    root = TreeNode(1, TreeNode(2), TreeNode(3))

    def total(node):
        if node is None:
            return 0
        return ____
    return total(root)


# 14. MAX DEPTH — the classic. 1 + the deeper of the two sides ---------------
# GOAL: depth of (1, left=(2, left=4), right=3) -> 3.
# HINT:  1 + max(depth(node.left), depth(node.right))
@exercise(expected=3)
def ex14_max_depth():
    root = TreeNode(1, TreeNode(2, TreeNode(4)), TreeNode(3))

    def depth(node):
        if node is None:
            return 0
        return ____
    return depth(root)


# =========================================================================== #
#  TYPE HINTS  (annotations don't change behavior, but interviewers read them)#
# =========================================================================== #

# 15. TYPED FUNCTION — list[int] in, int out --------------------------------
# GOAL: total([1, 2, 3]) -> 6.  (The signature says list[int] -> int.)
# HINT:  sum(nums)
@exercise(expected=6)
def ex15_typed_function():
    def total(nums: list[int]) -> int:
        return ____
    return total([1, 2, 3])


# 16. OPTIONAL — a value that might be missing (None) ------------------------
# GOAL: first([]) returns None -> the check is True.
# HINT:  None           (Optional[int] == int | None; the empty case returns None)
@exercise(expected=True)
def ex16_optional():
    def first(nums: list[int]) -> Optional[int]:
        if not nums:
            return ____
        return nums[0]
    return first([]) is None


# 17. GENERIC — identity keeps whatever type you give it ---------------------
# GOAL: identity(42) -> 42.  (def f(x: T) -> T  is TS's  f<T>(x: T): T.)
# HINT:  x
@exercise(expected=42)
def ex17_generic():
    T = TypeVar("T")

    def identity(x: T) -> T:
        return ____
    return identity(42)


# 18. A STACK CLASS — wrap a list behind push/pop/peek -----------------------
# GOAL: after push(1), push(2), peek() -> 2 (the top, without removing it).
# HINT:  self.items[-1]   (the last element is the top of the stack)
@exercise(expected=2)
def ex18_stack_class():
    class Stack:
        def __init__(self):
            self.items = []

        def push(self, x):
            self.items.append(x)

        def pop(self):
            return self.items.pop()

        def peek(self):
            return ____
    s = Stack()
    s.push(1)
    s.push(2)
    return s.peek()


# =========================================================================== #
#  scoreboard — run the file to see it; nothing to edit below                  #
# =========================================================================== #
def _run():
    passed = todo = failed = 0
    print("\n  WORKSHEET 07a — Classes & Types\n  " + "─" * 48)
    for name, fn, expected in EXERCISES:
        try:
            got = fn()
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
