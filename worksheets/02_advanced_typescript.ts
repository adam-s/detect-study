/**
 * WORKSHEET 02 — Advanced TypeScript  (the type-system muscles)
 * =============================================================
 *
 * The companion to 01_comprehensions.py, but for the TypeScript you'll lean on in
 * the extension + fake-site + agent UI: generics, discriminated unions, type guards,
 * `satisfies`, assertion functions, `as const`, branded types, conditional types.
 *
 * The rule these follow in real code: push correctness into the *types* so the runtime
 * stays thin and you never reach for `any`. Each exercise pairs an advanced TYPE feature
 * with a small RUNTIME check, so you can see it actually work.
 *
 * HOW TO USE THIS FILE
 * --------------------
 * Each exercise has exactly ONE blank: the token  ____  (four underscores).
 * Replace every  ____  with the code that makes the exercise's GOAL true.
 * Read the GOAL and HINT, then write it from memory.
 *
 * The file ALWAYS runs — an unfilled  ____  is just an undefined name, which the
 * harness catches and reports as TODO. Running it prints a scoreboard:
 *     ✓ PASS  you got it right
 *     … TODO  still a  ____  here (not done yet)
 *     ✗ FAIL  you filled it in but the answer is wrong (got vs want shown)
 *
 * HOW TO RUN IT  (no installs — Node 24 strips the types and runs it natively)
 * -----------------------------------------------------------------------------
 * From the repo root (/Users/adamsohn/Projects/detect-study):
 *
 *     node worksheets/02_advanced_typescript.ts
 *     # on Node 22, add the flag:  node --experimental-strip-types worksheets/02_advanced_typescript.ts
 *
 * Re-run after each blank you fill. Goal: turn the whole board green (exit code 0).
 *
 * Tip: your editor's TypeScript checker is a SECOND scoreboard — a red squiggle under
 * a filled-in line means the types don't line up even if the runtime value is right.
 * Advanced TS is judged on both.
 */

// --------------------------------------------------------------------------- //
//  harness — you don't need to edit anything in this block                     //
// --------------------------------------------------------------------------- //
type Exercise = { name: string; expected: unknown; fn: () => unknown | Promise<unknown> };
const EXERCISES: Exercise[] = [];

/** Register an exercise with its expected return value. */
function ex(name: string, expected: unknown, fn: () => unknown | Promise<unknown>): void {
  EXERCISES.push({ name, expected, fn });
}

/** Structural deep-equality so array/object answers compare by value. */
function eq(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== typeof b || a === null || b === null) return false;
  if (typeof a === 'object') {
    const ao = a as Record<string, unknown>;
    const bo = b as Record<string, unknown>;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    const ak = Object.keys(ao);
    const bk = Object.keys(bo);
    if (ak.length !== bk.length) return false;
    return ak.every((k) => eq(ao[k], bo[k]));
  }
  return false;
}

/** Exhaustiveness helper — used in the discriminated-union exercise. */
function assertNever(x: never): never {
  throw new Error('unexpected variant: ' + JSON.stringify(x));
}

// Shared fixtures for the `as const` / `satisfies` exercises (ex04, ex20).
const ROLES = ['admin', 'user', 'guest'] as const;
type Role = (typeof ROLES)[number]; // 'admin' | 'user' | 'guest'
const ROLE_LABELS = {
  admin: 'Admin',
  user: 'User',
  guest: 'Guest',
} satisfies Record<Role, string>; // satisfies = "check every Role key is present" but keep literal value types

// =========================================================================== //
//  THE EXERCISES — fill in every  ____                                         //
// =========================================================================== //

// 1. GENERICS — a function that works for any element type ---------------------
// GOAL: return the LAST element of the array.
// HINT: index with  xs.length - 1
// real: you'll write generic helpers like this all over the extension's lib/.
ex('ex01_generics_last', 'c', () => {
  function last<T>(xs: T[]): T | undefined {
    return xs[xs.length - 1];
  }
  return last(['a', 'b', 'c']);
});

// 2. keyof + INDEXED ACCESS — type-safe property read -------------------------
// GOAL: return the value at key `k`. The return type T[K] is inferred from K.
// HINT:  o[k]
// real: a typed `pluck(record, field)` over rows scraped from the fake site.
ex('ex02_keyof_indexed', 30, () => {
  function pluck<T, K extends keyof T>(o: T, k: K): T[K] {
    return o[k];
  }
  return pluck({ name: 'amy', age: 30 }, 'age');
});

// 3. INTERSECTION TYPES — merge two objects into A & B ------------------------
// GOAL: spread both objects so the result has all keys of a AND b.
// HINT:  { ...a, ...b }  — fill the second spread.
ex('ex03_intersection', { a: 1, b: 2 }, () => {
  function merge<A extends object, B extends object>(a: A, b: B): A & B {
    return { ...a, ...b };
  }
  return merge({ a: 1 }, { b: 2 });
});

// 4. `as const` + TYPE PREDICATE — derive a union, then guard against it -------
// GOAL: return true when `s` is one of the ROLES.  `s is Role` narrows the caller.
// HINT:  (ROLES as readonly string[]).includes(s)
// real: validating a role/severity string coming off the wire.
ex('ex04_as_const_guard', true, () => {
  function isRole(s: string): s is Role {
    return (ROLES as readonly string[]).includes(s);
  }
  return isRole('user');
});

// 5. DISCRIMINATED UNION — switch on the `kind` tag, exhaustively -------------
// GOAL: area of a square is side * side.
// HINT:  sh.s * sh.s   (inside `case 'square'`, TS has narrowed sh to the square)
// real: this is exactly how chat-turn / inspection-item variants get handled.
ex('ex05_discriminated_union', 9, () => {
  type Shape = { kind: 'circle'; r: number } | { kind: 'square'; s: number };
  function area(sh: Shape): number {
    switch (sh.kind) {
      case 'circle':
        return Math.PI * sh.r ** 2;
      case 'square':
        return sh.s ** 2;
      default:
        return assertNever(sh); // compile error here if you add a variant and forget a case
    }
  }
  return area({ kind: 'square', s: 3 });
});

// 6. USER-DEFINED TYPE GUARD (`a is Cat`) — narrow inside .filter() -----------
// GOAL: count the cats. isCat narrows so pets.filter(isCat) is Cat[].
// HINT:  a.kind === 'cat'
ex('ex06_type_guard', 2, () => {
  type Cat = { kind: 'cat'; meow: () => string };
  type Dog = { kind: 'dog'; bark: () => string };
  function isCat(a: Cat | Dog): a is Cat {
    return a.kind === 'cat';
  }
  const pets: (Cat | Dog)[] = [
    { kind: 'cat', meow: () => 'meow' },
    { kind: 'dog', bark: () => 'woof' },
    { kind: 'cat', meow: () => 'meow' },
  ];
  return pets.filter(isCat).length;
});

// 7. `in` NARROWING — pick the branch by which property exists ----------------
// GOAL: a dog has a `bark` method, so this returns 'woof'.
// HINT:  'bark'   (the property name, as a string, on the left of `in`)
ex('ex07_in_narrowing', 'woof', () => {
  type Cat = { meow: () => string };
  type Dog = { bark: () => string };
  function speak(a: Cat | Dog): string {
    if ('bark' in a) return a.bark(); // after the guard, TS knows `a` is Dog
    return a.meow();
  }
  return speak({ bark: () => 'woof' });
});

// 8. ASSERTION FUNCTION (`asserts v is T`) — narrow by throwing ----------------
// GOAL: after assertDefined(x), x is a string, so x.length is allowed.
// HINT: throw when the value is null/undefined:  v == null
// real: assertDefined(scrapedField) before you use it downstream.
ex('ex08_assertion_fn', 2, () => {
  function assertDefined<T>(v: T | null | undefined): asserts v is T {
    if (!v) throw new Error('missing value');
  }
  function lengthOf(x?: string): number {
    assertDefined(x);
    return x.length;
  }
  return lengthOf('hi');
});

// 9. `satisfies` — check a config's shape WITHOUT widening its literal types ---
// GOAL: read the port. `satisfies` validated the shape but kept port: 5432 literal.
// HINT:  'port'   (bracket-access the key)
// real: typing the env/config object in the background service worker.
ex('ex09_satisfies', 5432, () => {
  const config = {
    host: 'localhost',
    port: 5432,
  } satisfies Record<string, string | number>;
  return config['port'];
});

// 10. FUNCTION OVERLOADS — one impl, two typed call signatures ----------------
// GOAL: call the array overload → length 3.
// HINT:  [1, 2, 3]
ex('ex10_overloads', 3, () => {
  function size(x: string): number;
  function size(x: unknown[]): number;
  function size(x: string | unknown[]): number {
    return x.length;
  }
  return size("ads");
});

// 11. GENERIC CONSTRAINT + Record — index a list by id -----------------------
// GOAL: look up the row with id 2 and read its name → 'b'.
// HINT:  2
// real: turning a vehicles[] response into a by-id lookup.
ex('ex11_record_index', 'b', () => {
  function index<T extends { id: number }>(xs: T[]): Record<number, T> {
    const out: Record<number, T> = {};
    for (const x of xs) out[x.id] = x;
    return out;
  }
  const r = index([
    { id: 1, n: 'a' },
    { id: 2, n: 'b' },
  ]);
  return r[2].n;
});

// 12. Pick<T, K> — build a typed subset object -------------------------------
// GOAL: keep only keys 'a' and 'c'.
// HINT:  ['a', 'c']
ex('ex12_pick', { a: 1, c: 3 }, () => {
  function pick<T, K extends keyof T>(o: T, keys: K[]): Pick<T, K> {
    const out = {} as Pick<T, K>;
    for (const k of keys) out[k] = o[k];
    return out;
  }
  return pick({ a: 1, b: 2, c: 3 }, ['a', 'c']);
});

// 13. Partial<T> — defaults overridden by a partial patch --------------------
// GOAL: defaults {a:1,b:2} with override {b:9} → {a:1,b:9}.
// HINT:  overrides   (spread the patch AFTER the defaults)
ex('ex13_partial_defaults', { a: 1, b: 9 }, () => {
  function withDefaults<T extends object>(defaults: T, overrides: Partial<T>): T {
    return { ...defaults, ...overrides };
  }
  return withDefaults({ a: 1, b: 2 }, { b: 9 });
});

// 14. BRANDED / NOMINAL TYPE — a string the type system won't confuse --------
// GOAL: greet a UserId. Only toUserId() can produce one (a raw string won't type-check).
// HINT:  toUserId('u1')
ex('ex14_branded_type', 'hi u1', () => {
  type UserId = string & { readonly __brand: 'UserId' };
  const toUserId = (s: string): UserId => s as UserId;
  function greet(id: UserId): string {
    return 'hi ' + id;
  }
  return greet(toUserId("u1"));
});

// 15. ReturnType<typeof fn> — derive a type from a value ----------------------
// GOAL: read the `name` field off a value typed by what makeUser() returns.
// HINT:  'name'
// real: deriving response types from a fetch wrapper instead of re-declaring them.
ex('ex15_returntype', 'amy', () => {
  function makeUser() {
    return { id: 1, name: 'amy' };
  }
  type User = ReturnType<typeof makeUser>;
  const u: User = makeUser();
  return u["name"];
});

// 16. TEMPLATE LITERAL TYPE — `on${Capitalize<...>}` event-handler keys -------
// GOAL: turn 'click' into 'onClick'.
// HINT:  event[0].toUpperCase()
ex('ex16_template_literal', 'onClick', () => {
  type Handler = `on${Capitalize<string>}`; // 'onClick' fits this type; 'click' would not
  function toHandler(event: string): Handler {
    return ('on' + event[0].toUpperCase() + event.slice(1)) as Handler;
  }
  return toHandler('click');
});

// 17. `unknown` NARROWING — the safe alternative to `any` ---------------------
// GOAL: coerce a string input to a number. typeof-narrow before using it.
// HINT:  'string'
// real: parsing untyped JSON that crossed a message boundary.
ex('ex17_unknown_narrowing', 42, () => {
  function asNumber(x: unknown): number {
    if (typeof x === 'number') return x;
    if (typeof x === 'string') return Number(x);
    return NaN;
  }
  return asNumber('42');
});

// 18. `this` RETURN TYPE — a fluent builder that chains -----------------------
// GOAL: chain .where().where() then build the clause.
// HINT:  q.build()
ex('ex18_this_builder', 'a=1 AND b=2', () => {
  class Query {
    #parts: string[] = [];
    where(cond: string): this {
      this.#parts.push(cond);
      return this; // `this` return type is what lets the chain keep the subclass type
    }
    build(): string {
      return this.#parts.join(' AND ');
    }
  }
  const q = new Query().where('a=1').where('b=2');
  return q.build();
});

// 19. CONDITIONAL TYPE + `infer` — unwrap a Promise's value type -------------
// GOAL: await the async function to get its number.
// HINT:  getVal
// (the Unwrap<T> type below is the type-level version of what `await` does at runtime)
ex('ex19_conditional_infer', 7, async () => {
  type Unwrap<T> = T extends Promise<infer U> ? U : T;
  async function getVal(): Promise<number> {
    return 7;
  }
  const v: Unwrap<ReturnType<typeof getVal>> = await getVal();
  return v;
});

// 20. `satisfies Record<Union, V>` — exhaustive, literal-preserving lookup ----
// GOAL: read the label for the 'user' role from ROLE_LABELS (defined up top).
// HINT:  'user'
// real: a complete label/price map keyed by a closed union — miss a key and it won't compile.
ex('ex20_satisfies_record', 'User', () => {
  return ROLE_LABELS['user'];
});

// =========================================================================== //
//  scoreboard — run the file to see it; nothing to edit below                  //
// =========================================================================== //
const show = (v: unknown): string => (v === undefined ? 'undefined' : JSON.stringify(v));

async function run(): Promise<number> {
  let passed = 0;
  let todo = 0;
  let failed = 0;
  console.log('\n  WORKSHEET 02 — Advanced TypeScript\n  ' + '─'.repeat(48));
  for (const { name, expected, fn } of EXERCISES) {
    let got: unknown;
    try {
      got = await fn();
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (e instanceof ReferenceError && msg.includes('____')) {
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
      console.log(`  ✗  ${name.padEnd(26)} FAIL  got ${show(got)}, want ${show(expected)}`);
    }
  }
  console.log('  ' + '─'.repeat(48));
  console.log(`  ${passed} passed · ${todo} todo · ${failed} failed  (of ${EXERCISES.length})\n`);
  return todo === 0 && failed === 0 ? 0 : 1;
}

run().then((code) => process.exit(code));
