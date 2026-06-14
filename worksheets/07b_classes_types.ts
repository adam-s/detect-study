/**
 * WORKSHEET 07b — Classes & Types  (class · interface · linked list · tree · generics)
 * ====================================================================================
 *
 * Objects and types. Interviews keep two structures here that they love most: the
 * LINKED-LIST node and the TREE node. Drill these and "reverse a linked list" /
 * "max depth of a tree" stop being scary.
 *
 * This is the TWIN of 07a_classes_types.py — same 18 exercises, same order, same
 * expected answers. Do this TS one FIRST (your stronger language), then rebuild the
 * SAME idea in Python. The shape stays the same; only the words change:
 *
 *     class C { constructor(){} }   <->  class C:  def __init__(self): ...
 *     this.x                        <->  self.x
 *     new C(...)                    <->  C(...)            (Python has no `new`)
 *     interface Point {x:number}    <->  @dataclass / class Point:  x: int
 *     extends Base                  <->  class Child(Base):
 *     function f<T>(x: T): T        <->  def f(x: T) -> T:   (TypeVar T)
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
 *     npx tsx worksheets/07b_classes_types.ts
 *     # or:  deno run worksheets/07b_classes_types.ts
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
//  THE BASICS — constructor, this, methods                                    //
// =========================================================================== //

// 1. A CLASS WITH A METHOD — area of a rectangle -----------------------------
// GOAL: new Rectangle(3, 4).area() -> 12.
// HINT:  this.w * this.h     (a method reads its own fields through `this`)
exercise("ex01_class_method", 12, () => {
  class Rectangle {
    constructor(public w: number, public h: number) {}
    area() {
      return ____;
    }
  }
  return new Rectangle(3, 4).area();
});

// 2. STORE A FIELD — constructor saves the argument on `this` -----------------
// GOAL: new Dog("Rex").name -> "Rex".
// HINT:  name            (assign the parameter to this.name)
exercise("ex02_store_field", "Rex", () => {
  class Dog {
    name: string;
    constructor(name: string) {
      this.name = ____;
    }
  }
  return new Dog("Rex").name;
});

// 3. MUTATING METHOD — a counter that increments itself ----------------------
// GOAL: after two inc() calls, count is 2.
// HINT:  this.count     (the thing being incremented)
exercise("ex03_mutating_method", 2, () => {
  class Counter {
    count = 0;
    inc() {
      this.count += 1;
    }
  }
  const c = new Counter();
  c.inc();
  c.inc();
  return c.count;
});

// 4. DEFAULT FIELD — a constructor argument with a default -------------------
// GOAL: new Config() with no args has debug === false.
// HINT:  false          (the default value of the debug parameter)
exercise("ex04_default_field", false, () => {
  class Config {
    constructor(public debug: boolean = ____) {}
  }
  return new Config().debug;
});

// =========================================================================== //
//  STRUCTURED DATA, toString, static, getter                                  //
// =========================================================================== //

// 5. INTERFACE — a typed shape; equal fields => structurally equal -----------
// GOAL: two Points with the same fields compare equal -> true.
// HINT:  2              (give b the same y as a)
exercise("ex05_interface", true, () => {
  interface Point { x: number; y: number; }
  const a: Point = { x: 1, y: 2 };
  const b: Point = { x: 1, y: ____ };
  return JSON.stringify(a) === JSON.stringify(b);
});

// 6. toString — how an object prints itself ----------------------------------
// GOAL: new Point(1, 2).toString() -> "Point(1, 2)".
// HINT:  `Point(${this.x}, ${this.y})`   (a template literal, like Python's f-string)
exercise("ex06_to_string", "Point(1, 2)", () => {
  class Point {
    constructor(public x: number, public y: number) {}
    toString() {
      return ____;
    }
  }
  return new Point(1, 2).toString();
});

// 7. STATIC METHOD — an alternate constructor --------------------------------
// GOAL: Temp.fromFahrenheit(212).celsius -> 100.
// HINT:  (f - 32) * 5 / 9     (the value passed to new Temp(...))
exercise("ex07_static_method", 100, () => {
  class Temp {
    constructor(public celsius: number) {}
    static fromFahrenheit(f: number): Temp {
      return new Temp(____);
    }
  }
  return Temp.fromFahrenheit(212).celsius;
});

// 8. GETTER — a computed field you read WITHOUT parentheses -------------------
// GOAL: new Circle(5).diameter -> 10  (note: no () after diameter).
// HINT:  this.r * 2
exercise("ex08_getter", 10, () => {
  class Circle {
    constructor(public r: number) {}
    get diameter() {
      return ____;
    }
  }
  return new Circle(5).diameter;
});

// =========================================================================== //
//  INHERITANCE                                                                 //
// =========================================================================== //

// 9. SUBCLASS + OVERRIDE — Dog is an Animal that speaks differently ----------
// GOAL: new Dog().speak() -> "woof".
// HINT:  Animal         (class Dog extends Animal { ... })
exercise("ex09_inheritance", "woof", () => {
  class Animal {
    speak() {
      return "...";
    }
  }
  class Dog extends ____ {
    speak() {
      return "woof";
    }
  }
  return new Dog().speak();
});

// 10. super() — call the parent constructor ----------------------------------
// GOAL: new Child("Sam").name -> "Sam" (name is set by the parent's constructor).
// HINT:  super          (super(name) runs the Base constructor first)
exercise("ex10_super", "Sam", () => {
  class Base {
    name: string;
    constructor(name: string) {
      this.name = name;
    }
  }
  class Child extends Base {
    greeting = "hi";
    constructor(name: string) {
      ____(name);
    }
  }
  return new Child("Sam").name;
});

// =========================================================================== //
//  LINKED LIST  (the #1 structure interviews build by hand)                   //
// =========================================================================== //

class ListNode {
  // A singly-linked list node: a value plus a pointer to the next node.
  constructor(public val: number, public next: ListNode | null = null) {}
}

// 11. TRAVERSE — walk a list, collecting values ------------------------------
// GOAL: 1 -> 2 -> 3 collected into [1, 2, 3].
// HINT:  node.next      (advance the pointer to the next node)
exercise("ex11_traverse", [1, 2, 3], () => {
  const head = new ListNode(1, new ListNode(2, new ListNode(3)));
  const out: number[] = [];
  let node: ListNode | null = head;
  while (node) {
    out.push(node.val);
    node = ____;
  }
  return out;
});

// 12. REVERSE — the classic. Flip each .next to point backward ---------------
// GOAL: 1 -> 2 -> 3 reversed, read back as [3, 2, 1].
// HINT:  prev           (point the current node's .next at the node behind it)
exercise("ex12_reverse_list", [3, 2, 1], () => {
  const head = new ListNode(1, new ListNode(2, new ListNode(3)));
  let prev: ListNode | null = null;
  let node: ListNode | null = head;
  while (node) {
    const nxt: ListNode | null = node.next; // remember where we were going
    node.next = ____;                       // THE TRICK: bend the arrow backward
    prev = node;                            // prev creeps forward
    node = nxt;                             // so does node
  }
  const out: number[] = [];
  let p = prev; // prev is the new head
  while (p) {
    out.push(p.val);
    p = p.next;
  }
  return out;
});

// =========================================================================== //
//  BINARY TREE  (recursion's natural home)                                    //
// =========================================================================== //

class TreeNode {
  // A binary tree node: a value plus left and right child pointers.
  constructor(
    public val: number,
    public left: TreeNode | null = null,
    public right: TreeNode | null = null,
  ) {}
}

// 13. SUM A TREE — recurse into both children --------------------------------
// GOAL: sum of (1, left=2, right=3) -> 6.
// HINT:  node.val + total(node.left) + total(node.right)
exercise("ex13_tree_sum", 6, () => {
  const root = new TreeNode(1, new TreeNode(2), new TreeNode(3));
  function total(node: TreeNode | null): number {
    if (node === null) return 0;
    return ____;
  }
  return total(root);
});

// 14. MAX DEPTH — the classic. 1 + the deeper of the two sides ---------------
// GOAL: depth of (1, left=(2, left=4), right=3) -> 3.
// HINT:  1 + Math.max(depth(node.left), depth(node.right))
exercise("ex14_max_depth", 3, () => {
  const root = new TreeNode(1, new TreeNode(2, new TreeNode(4)), new TreeNode(3));
  function depth(node: TreeNode | null): number {
    if (node === null) return 0;
    return ____;
  }
  return depth(root);
});

// =========================================================================== //
//  TYPES & GENERICS                                                            //
// =========================================================================== //

// 15. TYPED FUNCTION — number[] in, number out -------------------------------
// GOAL: total([1, 2, 3]) -> 6.  (The signature says number[] -> number.)
// HINT:  nums.reduce((a, b) => a + b, 0)
exercise("ex15_typed_function", 6, () => {
  function total(nums: number[]): number {
    return ____;
  }
  return total([1, 2, 3]);
});

// 16. NULLABLE — a value that might be missing (null) ------------------------
// GOAL: first([]) returns null -> the check is true.
// HINT:  null           (number | null; the empty case returns null)
exercise("ex16_nullable", true, () => {
  function first(nums: number[]): number | null {
    if (nums.length === 0) return ____;
    return nums[0];
  }
  return first([]) === null;
});

// 17. GENERIC — identity keeps whatever type you give it ---------------------
// GOAL: identity(42) -> 42.  (f<T>(x: T): T  is Python's  def f(x: T) -> T.)
// HINT:  x
exercise("ex17_generic", 42, () => {
  function identity<T>(x: T): T {
    return ____;
  }
  return identity(42);
});

// 18. A GENERIC STACK CLASS — wrap an array behind push/pop/peek -------------
// GOAL: after push(1), push(2), peek() -> 2 (the top, without removing it).
// HINT:  this.items[this.items.length - 1]   (the last element is the top)
exercise("ex18_stack_class", 2, () => {
  class Stack<T> {
    private items: T[] = [];
    push(x: T) { this.items.push(x); }
    pop(): T | undefined { return this.items.pop(); }
    peek(): T {
      return ____;
    }
  }
  const s = new Stack<number>();
  s.push(1);
  s.push(2);
  return s.peek();
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                 //
// =========================================================================== //
function eq(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
function run(): number {
  let passed = 0, todo = 0, failed = 0;
  console.log("\n  WORKSHEET 07b — Classes & Types\n  " + "─".repeat(48));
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
