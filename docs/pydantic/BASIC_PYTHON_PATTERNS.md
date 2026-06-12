# Basic Python Patterns — The Coding-Interview Fundamentals (as used in `pydantic_ai`)

> The everyday Python that shows up in coding challenges and on-site interviews —
> comprehensions, control flow, `with`, and "reorganize this data structure" — shown
> through **real, idiomatic examples** pulled from
> [`pydantic_ai_slim/pydantic_ai/`](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/).
>
> Companion to [ADVANCED_PYTHON_PATTERNS.md](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/ADVANCED_PYTHON_PATTERNS.md) (which covers
> the architecture-level stuff). This file is the bread and butter.

Every section gives **(a)** the interview-style generalized form and **(b)** a verified
`file:line` where this codebase does exactly that. Paths link from the repo root.

---

## 1. Comprehensions

The most-tested skill in any Python screen. The rule the codebase follows: a
comprehension should *transform or filter* — if it has side effects or won't fit on a
readable line or two, use a loop.

### List comprehension — map + (optional) filter
```python
# interview form: square the evens
squares = [x * x for x in nums if x % 2 == 0]
```
- [ext/langchain.py:71](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ext/langchain.py:71) — `[tool_from_langchain(tool) for tool in tools]`
- [_instructions.py:70](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_instructions.py:70) — wrap-or-passthrough in one line

### Dict comprehension — build a lookup, often with a filter
```python
# interview form: name -> value, dropping None values
clean = {k: v for k, v in raw.items() if v is not None}
```
- [usage.py:175](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/usage.py:175) — `{k: v for k, v in extracted_usage.__dict__.items() if v is not None}`
- [_run_context.py:225](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:225) — `{name: tool.tool_def for name, tool in self.tool_manager.tools.items()}`
- [_agent_graph.py:1697](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1697) — filter a dict by value: `{id: v for id, v in results.items() if v != 'skip'}`

### Set comprehension — dedupe a derived key (classic "collect the ids")
```python
# interview form: unique user ids seen
seen_ids = {row.user_id for row in rows}
```
- [tools.py:300](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:300) — `{c.tool_call_id for c in self.approvals}`
- [models/_tool_choice.py:81](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/_tool_choice.py:81) — `{t.name for t in model_request_parameters.output_tools}`

### Generator expression — stream without building a list (memory-cheap)
Feed straight into `any`/`all`/`sum`/`join` — no intermediate list.
- [toolsets/_tool_search.py:411](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/_tool_search.py:411) — `if not any(q.strip() for q in queries)`
- [_utils.py:766](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:766) — `', '.join(f'\`{k}\`' for k in _kwargs.keys())`

### Conditional assignment with the walrus (`:=`) inside a comprehension
```python
# interview form: keep only rows whose lookup succeeds, without computing it twice
result = {a: v for a in attrs if (v := lookup(a)) is not None}
```
- [format_prompt.py:224](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/format_prompt.py:224) — `{attr: str(value) for attr in cls._FIELD_ATTRIBUTES if (value := getattr(info, attr, None)) is not None}`

### Nested / flatten comprehension
```python
# interview form: flatten a list of lists
flat = [x for row in matrix for x in row]
```
- [capabilities/_ordering.py:32](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/capabilities/_ordering.py:32) — set-of-types per group: `[{type(leaf) for leaf in leaves} for leaves in cap_leaves]`

---

## 2. The built-in toolkit (`any` / `all` / `sorted` / `enumerate` / `zip` / `join`)

Interviewers love these because they separate people who write loops from people who
know the stdlib.

### `any()` / `all()` over a generator — short-circuit boolean
```python
# interview form: "is any item negative?" / "are all items valid?"
has_neg  = any(x < 0 for x in nums)
all_ok   = all(validate(x) for x in items)
```
- [_agent_graph.py:519](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:519) — `any(t.with_native == ToolSearchTool.kind for t in function_tools)`
- [toolsets/combined.py:50](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:50) — `all(new is old for new, old in zip(new_toolsets, self.toolsets))` (identity check across two lists)

### `sorted` / `min` / `max` with `key=`
```python
# interview form: sort objects by a field; pick the longest word
by_age  = sorted(people, key=lambda p: p.age)
longest = max(words, key=len)
```
- [messages.py:1545](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:1545) — `sorted(parts, key=lambda p: p.dynamic)`
- [capabilities/_tool_search.py:225](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/capabilities/_tool_search.py:225) — `sorted(newly_loaded, key=lambda td: td.name)`

### `enumerate` — index + value (never `range(len(...))`)
```python
for i, item in enumerate(items):
    ...
```
- [_agent_graph.py:1904](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1904) — `for index, call in enumerate(tool_calls)`

### `zip` — walk two sequences in lockstep
```python
for name, value in zip(names, values):
    ...
```
- [toolsets/combined.py:70](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:70) — `for toolset, tools in zip(self.toolsets, toolsets_tools)`
- [_output.py:1116](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_output.py:1116) — `zip(self._processors.keys(), json_schemas)`

### `str.join` — build strings without `+=` in a loop
```python
csv_line = ', '.join(str(x) for x in row)
report   = '\n'.join(lines)
```
- [exceptions.py:305](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/exceptions.py:305) — `'\n'.join(lines)`
- [mcp.py:2248](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/mcp.py:2248) — `', '.join(repr(n) for n in conflicts)`

---

## 3. Reorganizing a data structure

The single most common "live coding" prompt: *take this flat list and group/index/merge
it.* These are the exact tools to reach for.

### Group items into buckets — `defaultdict(list)`
This is **the** canonical "group these records by category" answer. The codebase's own
version, almost verbatim what you'd write on a whiteboard:
```python
# interview form: group transactions by type
groups: dict[str, list[Txn]] = defaultdict(list)
for txn in transactions:
    groups[txn.type].append(txn)
```
- [_agent_graph.py:1553](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1553) — `tool_calls_by_kind: dict[...] = defaultdict(list)` then `tool_calls_by_kind[kind].append(call)` ([1560](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1560))

### Count occurrences — `defaultdict(int)` (or `collections.Counter`)
```python
counts: dict[str, int] = defaultdict(int)
for word in words:
    counts[word] += 1
```
- [models/xai.py:1346](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/xai.py:1346) — `tool_counts: dict[str, int] = defaultdict(int)`

### Group consecutive runs — `itertools.groupby`
```python
# interview form: collapse consecutive equal items (input must be pre-sorted on the key)
for key, group in itertools.groupby(items, key=keyfn):
    ...
```
- [models/instrumented.py:224](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/instrumented.py:224) — `itertools.groupby(message.parts, key=lambda p: isinstance(p, SystemPromptPart))`

### Accumulate into a nested container — `dict.setdefault`
"Insert the key with a default the first time, then append":
```python
# interview form: adjacency list
graph.setdefault(node, []).append(neighbor)
```
- [messages.py:2265](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2265) — `body.setdefault('tool_calls', []).append(...)`
- [_spec.py:194](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_spec.py:194) — `registry.setdefault(name, cls)` ("first writer wins")

### Merge dicts — `{**a, **b}` (right side wins)
```python
merged = {**defaults, **overrides}
```
- [function_signature.py:523](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/function_signature.py:523) — `{**required_params, **optional_params}`
- [messages.py:2534](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2534) — `{**existing, **self.provider_details}`

---

## 4. Control flow

### Guard clauses / early return — flatten the nesting
The codebase strongly prefers returning early over an `else` pyramid:
```python
def handle(x):
    if x is None:
        return default          # bail early
    if not x.valid:
        raise ValueError(...)    # bail early
    return do_work(x)            # happy path, un-indented
```
- [_agent_graph.py:1439](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1439) — `if not any(...): return ...` then proceeds with the main logic unindented

### Ternary — one-line conditional value
```python
status = 'even' if n % 2 == 0 else 'odd'
```
- [toolsets/function.py:612](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/function.py:612) — `max_retries = tool.max_retries if tool.max_retries is not None else self.max_retries` (the classic "use override, else fall back to default")
- [_instructions.py:73](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_instructions.py:73) — wrap-or-passthrough

### Walrus in a condition — assign + test at once
```python
# interview form: only enter the block if the lookup found something — and reuse it
if (match := pattern.search(line)):
    use(match)
```
- [_utils.py:684](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:684) — `if title := schema.get('title'):`
- [toolsets/combined.py:73](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:73) — `if existing_tool := all_tools.get(name):`
- [_agent_graph.py:150](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:150) — chained walrus + `isinstance` in one `if` (peeking at the last message)

### `for ... else` — "did the loop find it?" without a flag variable
The `else` runs only if the loop completed *without* `break`:
```python
for item in items:
    if item.matches(target):
        result = item
        break
else:
    raise NotFound(target)   # loop never broke
```
- [tool_manager.py:366](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tool_manager.py:366) — builds an "available tools" message in the `else` branch of a search loop

---

## 5. Using context (`with` statements)

The interview point: anything you *open* you should close deterministically — `with`
guarantees cleanup even on exception. Use `try/finally` when there's no context manager.

### `try / finally` — guaranteed cleanup
```python
resource = acquire()
try:
    use(resource)
finally:
    resource.release()   # runs no matter what
```
- [_utils.py:89](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:89), [_utils.py:114](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:114) — reset/cleanup in `finally`
- [toolsets/_dynamic.py:118](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/_dynamic.py:118) — `finally:` to restore state after a scoped operation

> The codebase's *heavy* use of `with` / `async with` for resource lifecycle is covered in
> [ADVANCED_PYTHON_PATTERNS.md §15](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/ADVANCED_PYTHON_PATTERNS.md) — start there for the
> context-manager-authoring side.

---

## 6. Exception handling

### A custom exception hierarchy — catch broad or narrow
A clean, interview-quotable hierarchy: a base class per error *family*, specific
subclasses underneath, so callers can `except AgentRunError` (broad) or
`except ModelHTTPError` (narrow).
```python
class AppError(RuntimeError): ...          # base
class ModelAPIError(AppError): ...          # family
class ModelHTTPError(ModelAPIError): ...    # specific
```
- [exceptions.py:181](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/exceptions.py:181) — `AgentRunError(RuntimeError)` (base)
- [exceptions.py:236](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/exceptions.py:236) — `ModelAPIError(AgentRunError)` → [250](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/exceptions.py:250) `ModelHTTPError(ModelAPIError)`
- [exceptions.py:159](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/exceptions.py:159) — `UserError(RuntimeError)` (separates *user mistakes* from *runtime failures*)

### Raise the *specific* error, with a useful message
```python
raise ValueError(f'Unknown tool {name!r}; available: {", ".join(available)}')
```
- [tool_manager.py:366](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tool_manager.py:366) — error message lists valid options (great UX, and a common interview "nice touch")

---

## 7. Slicing & unpacking

### Slicing — first/last/rest without index math
```python
first, last  = seq[0], seq[-1]
head, *tail  = seq          # unpack: head=seq[0], tail=seq[1:]
body         = seq[:-1]     # everything but the last
```
- [_agent_graph.py:298](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:298) — `if messages and (last_message := messages[-1]):` (guard-then-grab-last)
- [toolsets/combined.py:74](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:74) — capitalize via slicing: `label[0].upper() + label[1:]`

### `*args` / `**kwargs` — forwarding and spreading
```python
def wrapper(*args, **kwargs):
    return func(*args, **kwargs)         # forward everything
gathered = await asyncio.gather(*tasks)   # spread a list into positional args
```
- [_utils.py:120](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:120) — `return func(*args, **kwargs)`
- [_utils.py:249](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:249) — `await asyncio.gather(*tasks, return_exceptions=True)`

---

## Cheat sheet — what to reach for when

| The prompt says… | Reach for | Example here |
|---|---|---|
| "transform / filter this list" | list comp | [ext/langchain.py:71](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ext/langchain.py:71) |
| "build a lookup table" | dict comp | [usage.py:175](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/usage.py:175) |
| "collect unique X" | set comp | [tools.py:300](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:300) |
| "group by category" | `defaultdict(list)` | [_agent_graph.py:1553](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1553) |
| "count occurrences" | `defaultdict(int)` / `Counter` | [models/xai.py:1346](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/xai.py:1346) |
| "is there any / are all" | `any()` / `all()` + genexpr | [_agent_graph.py:519](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:519) |
| "sort by a field" | `sorted(key=...)` | [messages.py:1545](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:1545) |
| "walk two lists together" | `zip` | [toolsets/combined.py:70](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:70) |
| "need the index too" | `enumerate` | [_agent_graph.py:1904](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1904) |
| "assign + test in one go" | walrus `:=` | [toolsets/combined.py:73](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/combined.py:73) |
| "use override else default" | ternary | [toolsets/function.py:612](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/function.py:612) |
| "merge two dicts" | `{**a, **b}` | [function_signature.py:523](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/function_signature.py:523) |
| "clean up no matter what" | `try/finally` or `with` | [_utils.py:89](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:89) |
| "reduce nesting" | guard clauses / early return | [_agent_graph.py:1439](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1439) |

---

### The meta-lesson for interviews

Notice what's *absent* from production code: no `range(len(x))`, no manual index
juggling, no `+=` string building in loops, no flag variables where `for/else` or `any()`
would do, no `if/else` pyramids where a guard clause works. **Idiomatic Python is mostly
about picking the built-in that already solves your problem** — comprehension, `defaultdict`,
`enumerate`, `zip`, walrus — and letting it carry the logic. That's exactly what
interviewers are listening for.
