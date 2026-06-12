# Advanced Python Patterns in `pydantic_ai` — A Field Study

> A study of *how* advanced Python patterns are actually applied in
> [`pydantic_ai_slim/pydantic_ai/`](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/) — not the patterns
> in the abstract, but the **paradigms of patterns**: the recurring idioms, *why*
> each is reached for, and *where* it lives.

Scope: 250 Python files, ~86,000 lines (the `pydantic_ai` package only; tests, docs,
and sibling packages excluded). Frequencies are from `ripgrep` over `*.py`; line
references were spot-verified by reading. All paths are relative to
[`pydantic_ai_slim/pydantic_ai/`](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/) unless linked.

---

## How to read this document

The library's central problem is being **provider-agnostic and end-to-end type-safe at
the same time**: one `Agent[Deps, Output]` API must work identically over a dozen LLM
backends whose wire formats disagree about everything, while still giving the user
(and *their* type checker) guarantees that code which type-checks will run. Almost every
pattern below is a tactic in service of that one strategy. So rather than list 20
isolated tricks, the patterns are grouped into the **four paradigms** they serve:

| Paradigm | The job it does | Patterns |
|---|---|---|
| **I. Type-Level Programming** | Encode contracts the type checker enforces; let users avoid `isinstance` | ABC, Generics, variance/bounded `TypeVar`, `Protocol`, `@overload`, `ParamSpec`, `Self` |
| **II. Declarative Data Modeling** | Make the data *be* the type; one definition serves runtime + schema + JSON | `@dataclass`, discriminated unions, `Literal`, `TypedDict`, `TypeAdapter`, `Annotated`, `replace()` |
| **III. Structured Async & Lifecycle** | Stream incrementally; manage resources; thread run-state without plumbing | async context managers, async generators, `ContextVar`, `cached_property` |
| **IV. Dispatch & Evolution** | Branch exhaustively on closed unions; evolve the API without breaking users | `match`/`case`, `@deprecated`, sentinel objects |

---

## Frequency at a glance

Counts are occurrences (`occ`) and the number of distinct files that contain the
pattern (`files`) — file-spread is the better signal of how *pervasive* an idiom is, vs.
how concentrated. Sorted within each paradigm.

| # | Pattern | occ | files | Paradigm |
|---|---|---:|---:|---|
| 10 | `Literal[...]` as enum | 514 | 87 | II |
| 8 | `@dataclass` | 296 | 134 | II |
| 5 | `@overload` | 298 | 53 | I |
| 16 | async generators (`AsyncIterator`/`yield`) | 270 | — | III |
| 12 | `TypedDict` | 116 | 30 | II |
| 13 | `Annotated[...]` + `Field` | 108 | 13 | II |
| 8b | `field(default_factory=)` | 85 | 36 | II |
| 12b | `TypeAdapter` | 81 | 29 | II |
| 8c | `kw_only=True` dataclasses | 71 | 29 | II |
| 20 | `@deprecated` | 71 | 26 | IV |
| 9 | discriminated unions (`Discriminator`/`Tag`) | 66 | — | II |
| 7 | `Self` | 55 | — | I |
| 2 | `Generic[...]` | 41 | 24 | I |
| 1 | `@abstractmethod` | 48 | 17 | I |
| 3 | `TypeVar(...)` | 48 | 25 | I |
| 15 | async context managers (`@asynccontextmanager`) | 47 | 32 | III |
| 4 | `class X(Protocol)` | 38 | 6 | I |
| 1b | `class X(ABC)` | 28 | 24 | I |
| 18 | `@cached_property` / `@cache` | 51 | ~18 | III |
| 17 | `ContextVar(...)` | 22 | 11 | III |
| 14 | `dataclasses.replace(...)` | ~20 | 11 | II |
| 19 | `match`/`case` | ~21 | ~12 | IV |
| 6 | `ParamSpec` | 8 | 4 | I |

*Honorable mentions used heavily but not "advanced":* `cast()` 186/49, `TYPE_CHECKING`
153/75, `@classmethod`/`@staticmethod` ~104 each. These are the connective tissue, not
the architecture.

---

# Paradigm I — Type-Level Programming

> *Goal:* push correctness into the type checker so the runtime stays thin and users
> never reach for `isinstance`. ABCs and Protocols split the contract space cleanly:
> **ABC for "the framework defines a closed slot you fill in"** (Model, Provider,
> Toolset), **Protocol for "you hand us any callable/object of the right shape"** (hooks,
> callbacks). Generics + variance make `Agent[Deps, Output]` compose safely;
> `@overload`/`ParamSpec`/`Self` make the surface ergonomic.

## 1. Abstract Base Classes (`ABC` + `@abstractmethod`) — 48 occ / 17 files

**The idiom here:** ABCs define the *provider-agnostic seams* of the framework. Each
core extension point is an ABC with a small set of `@abstractmethod`s that every concrete
backend must implement, plus concrete helper methods shared across all of them. This is
the backbone of "swap the model, keep the agent."

Generalized shape:
```python
class Model(ABC):
    @abstractmethod
    async def request(self, messages: list[ModelMessage], ...) -> ModelResponse: ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    # concrete, shared by ALL backends:
    def customize_request_parameters(self, p: ModelRequestParameters) -> ModelRequestParameters:
        return p
```

Canonical instances — these are the library's "spine":
- [models/\_\_init\_\_.py:709](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/__init__.py:709) — `StreamedResponse(ABC)`
- [providers/\_\_init\_\_.py:25](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/providers/__init__.py:25) — `Provider(ABC, Generic[InterfaceClient])`
- [agent/abstract.py:132](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/abstract.py:132) — `AbstractAgent(Generic[AgentDepsT, OutputDataT], ABC)`
- [toolsets/abstract.py:74](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/abstract.py:74) — `AbstractToolset(ABC, Generic[AgentDepsT])`
- [\_output.py:441](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_output.py:441) — `OutputSchema(ABC, Generic[OutputDataT])`
- [messages.py:193](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:193) — `FileUrl(ABC)` (base for `ImageUrl`/`AudioUrl`/`VideoUrl`/`DocumentUrl`)

> **Pattern-of-patterns note:** almost every ABC is *also* `Generic[...]`. The ABC fixes
> the *behavioral* contract; the generic parameter threads the *data* contract (deps,
> output) through it. That pairing is the single most characteristic type-level idiom in
> the codebase.

## 2. Generics (`Generic[T]`) — 41 occ / 24 files

**The idiom:** the dependency type and the output type are propagated as a *pair* through
the entire call graph — `Agent` → `AgentRun` → `RunContext` → `Tool` → `AgentStream` —
so a tool body sees correctly-typed `ctx.deps` and the final result is typed without a
cast anywhere.

```python
class AbstractAgent(Generic[AgentDepsT, OutputDataT], ABC): ...
class RunContext(Generic[RunContextAgentDepsT]): ...   # what a tool receives
class Tool(Generic[ToolAgentDepsT]): ...               # bound to the agent's deps
```

- [agent/abstract.py:132](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/abstract.py:132) — `AbstractAgent[AgentDepsT, OutputDataT]`
- [run.py:33](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/run.py:33) — `AgentRun(Generic[AgentDepsT, OutputDataT])`
- [\_run_context.py:37](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:37) — `RunContext(Generic[RunContextAgentDepsT])`
- [tools.py:441](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:441) — `Tool(Generic[ToolAgentDepsT])`
- [result.py:56](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/result.py:56) — `AgentStream(Generic[AgentDepsT, OutputDataT])`

## 3. Variance & bounded `TypeVar`s — 48 occ / 25 files

**The idiom — the subtlest type-level decision in the repo:** the *same* dependency
concept gets **two** TypeVars with opposite variance, depending on read/write position.
Deps are **contravariant** where they're consumed as input; the read-only `RunContext`
view declares them **covariant** so a `RunContext[Subclass]` is usable where
`RunContext[Base]` is expected. Output is **covariant**; validators that both accept and
return output use an **invariant** variant.

```python
AgentDepsT            = TypeVar('AgentDepsT', default=None, contravariant=True)  # consumed
RunContextAgentDepsT  = TypeVar('RunContextAgentDepsT', default=None, covariant=True)  # exposed read-only
OutputDataT           = TypeVar('OutputDataT', default=str, covariant=True)      # produced
OutputDataT_inv       = TypeVar('OutputDataT_inv', default=str)                  # in+out → invariant
PartT                 = TypeVar('PartT', bound=ManagedPart)                      # bounded
```

- [\_run_context.py:29](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:29) — `AgentDepsT` (contravariant)
- [\_run_context.py:32](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:32) — `RunContextAgentDepsT` (covariant)
- [output.py:39](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/output.py:39) — `OutputDataT` (covariant)
- [\_output.py:42](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_output.py:42) — `OutputDataT_inv` (invariant)
- [\_parts_manager.py:27](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_parts_manager.py:27) — `PartT = TypeVar('PartT', bound=ManagedPart)`

> Notice the `default=` on the TypeVars (PEP 696): `Agent` can be written bare
> (`Agent('openai:gpt-5')`) and still type-checks because `AgentDepsT` defaults to `None`.

## 4. Protocols (structural typing) — 38 occ / 6 files

**The idiom:** wherever the user supplies a *function or object we only call*, the
library accepts a `Protocol`, not a subclass — so users pass plain functions/lambdas with
zero inheritance. They cluster almost entirely in the **hooks** subsystem (one Protocol
per lifecycle event, each admitting both sync and async forms).

```python
class BeforeToolExecuteHookFunc(Protocol):
    def __call__(self, ctx: RunContext[Any], ...) -> Awaitable[None] | None: ...
```

- [capabilities/hooks.py:98–134](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/capabilities/hooks.py:98) — the full family: `BeforeRunHookFunc`, `AfterRunHookFunc`, `WrapRunHookFunc`, `OnRunErrorHookFunc`, `BeforeNodeRunHookFunc`, … `OnEventHookFunc`
- [mcp.py:1280](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/mcp.py:1280) — `CallToolFunc(Protocol)`
- [toolsets/abstract.py:26](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/toolsets/abstract.py:26) — `SchemaValidatorProt(Protocol)` (duck-typing Pydantic's `SchemaValidator`)
- [ui/_adapter.py:55](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ui/_adapter.py:55) — `StateHandler(Protocol)`

> **ABC vs Protocol, decided:** Protocols are concentrated in just 6 files but dense
> (38 occ) — they're the *user-facing callback* layer. ABCs (24 files) are the
> *framework-internal slot* layer. The split is deliberate and consistent.

## 5. `@overload` — 298 occ / 53 files

**The idiom:** overloads narrow return types based on argument *values* (`Literal`
flags), so users get the precise type without runtime branching or casts. Heaviest on the
`Agent` surface (30 overloads in [agent/\_\_init\_\_.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/__init__.py),
12 in [agent/abstract.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/abstract.py)) — overloaded
constructors/decorators and `run`/`run_sync`/`run_stream` families.

```python
@overload
def _traceparent(self, *, required: Literal[False]) -> str | None: ...
@overload
def _traceparent(self) -> str: ...
```

- [run.py:105](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/run.py:105) — `AgentRun._traceparent` (required-flag → nullable)
- [run.py:491](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/run.py:491) — `AgentRun.next` (node-type-dependent return)
- [agent/\_\_init\_\_.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/__init__.py) — 30 overloads (`@agent.tool` with/without `RunContext`, output-type variants)

## 6. `ParamSpec` (+ `Concatenate`) — 8 occ / 4 files

**The idiom:** preserve a user's *exact* tool-function signature through the registration
machinery, with `Concatenate` to model "we prepend a `RunContext` argument."

```python
ToolParams = ParamSpec('ToolParams')
ToolFuncContext = Callable[Concatenate[RunContext[AgentDepsT], ToolParams], Any]
```

- [tools.py:50 / 66](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:50) — `ToolParams` + `ToolFuncContext`
- [\_function_schema.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_function_schema.py) — `P = ParamSpec('P')` for signature-preserving schema extraction

## 7. `Self` — 55 occ

**The idiom:** async context-manager `__aenter__` and fluent/`with_*` builders return
`Self` so subclasses keep their own type through the call.

- [providers/\_\_init\_\_.py:86](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/providers/__init__.py:86) — `async def __aenter__(self) -> Self`
- [tools.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py), [models/\_\_init\_\_.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/__init__.py) — imported for builder returns

---

# Paradigm II — Declarative Data Modeling

> *Goal:* one declaration must serve three masters — a runtime object, a JSON
> (de)serialization schema, and a static type. The dominant choice is **plain
> `@dataclass` for internal/wire objects** (no validation cost, full control over
> mutation) with **Pydantic machinery (`Discriminator`, `TypeAdapter`, `Annotated`+`Field`)
> bolted on only where (de)serialization actually happens** — chiefly the message types
> in [messages.py](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py), which round-trip to and from
> every provider's wire format.

## 8. `@dataclass` (incl. `kw_only`, `field(default_factory=)`) — 296 occ / 134 files

The single most pervasive pattern (over *half* of all files). **The idiom:** message
parts and config objects are dataclasses, not `BaseModel`s — chosen for zero per-instance
validation overhead, explicit mutation control, and clean `replace()` semantics.
`kw_only=True` (71 occ) lets fields be added/reordered without breaking positional
construction; `field(default_factory=...)` (85 occ) supplies timestamps, IDs, and fresh
collections.

```python
@dataclass(kw_only=True)
class ToolCallPart:
    tool_name: str
    args: str | dict | None = None
    tool_call_id: str = field(default_factory=_generate_tool_call_id)
    part_kind: Literal['tool-call'] = 'tool-call'   # discriminator (see §9)
```

- [messages.py:1591](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:1591) — `TextPart`
- [messages.py:1770](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:1770) — `BaseToolCallPart` (`default_factory` ID)
- [messages.py:149](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:149) — `SystemPromptPart` (`default_factory=_now_utc`)
- [tools.py:256](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:256) — `DeferredToolRequests` (`default_factory=list`)

## 9. Discriminated / tagged unions — 66 occ (`Discriminator`/`Tag`)

**The idiom — the keystone of message (de)serialization:** every part carries a
`Literal` `part_kind`/`kind` field, and the union types wrap members in
`Annotated[..., Discriminator(...)]` so Pydantic routes a raw dict straight to the right
class with no trial-and-error validation. Where the tag isn't a plain field lookup, a
*callable* discriminator function is supplied.

```python
ModelMessage = Annotated[ModelRequest | ModelResponse, pydantic.Discriminator('kind')]
ModelResponsePart = Annotated[
    Annotated[TextPart, Tag('text')] | Annotated[ToolCallPart, Tag('tool-call')] | ...,
    Discriminator(_model_response_part_discriminator),
]
```

- [messages.py:2374](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2374) — `ModelMessage` (field discriminator `'kind'`)
- [messages.py:2075](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2075) — `ModelResponsePart` (callable discriminator)
- [messages.py:2036](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2036) — `ModelRequestPart`
- [messages.py:865](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:865) — `MultiModalContent`
- [messages.py:2009 / 2048](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2009) — the discriminator functions

## 10. `Literal[...]` as enum — 514 occ / 87 files

**The idiom:** `Literal` *replaces* `Enum` almost everywhere — finite string sets that are
JSON-native (no `.value` unwrapping) and double as union discriminators. (Actual `Enum`
subclasses: ~4.)

```python
FinishReason = Literal['stop', 'length', 'content_filter', 'tool_call', 'error']
ToolKind     = Literal['function', 'output', 'external', 'unapproved']
```

- [messages.py:114](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:114) — `FinishReason`; media-type aliases at [85](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:85)
- [tools.py:682](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:682) — `ToolKind`
- [settings.py:9](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/settings.py:9) — `ThinkingEffort`, `ThinkingLevel`

## 11. `TypedDict` — 116 occ / 30 files

**The idiom:** provider request/response payloads and the unified settings object are
`TypedDict`s (`total=False` for all-optional) — typed *and* directly splattable into
SDK/HTTP calls with no object↔dict conversion.

- [settings.py:81](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/settings.py:81) — `ModelSettings(TypedDict, total=False)` (the cross-provider settings contract)
- [models/gemini.py:564](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/gemini.py:564) — `_GeminiRequest` (+ nested `_GeminiContent`, `_GeminiGenerationConfig`)
- [models/openrouter.py:192](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/openrouter.py:192) — `OpenRouterProviderConfig`

## 12. `TypeAdapter` — 81 occ / 29 files

**The idiom:** validate/serialize complex *unions* (the message-history list, tool-return
content) without a wrapping model. `defer_build=True` postpones schema construction for
import-time speed; `ser_json_bytes='base64'` handles binary content.

```python
ModelMessagesTypeAdapter = pydantic.TypeAdapter(list[ModelMessage], ...)
tool_return_ta = pydantic.TypeAdapter(Any, defer_build=True, ser_json_bytes='base64')
```

- [messages.py:2378](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2378) — `ModelMessagesTypeAdapter` (public history serializer)
- [messages.py:1084](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:1084) — `tool_return_ta`

## 13. `Annotated[...]` + `Field` metadata — 108 occ / 13 files

**The idiom:** attach (de)serialization metadata to a field without changing its runtime
type — wire-name aliases (camelCase ↔ snake_case), back-compat `AliasChoices`,
`exclude=True` for private mirror fields, and `AfterValidator` for narrowing.

- [messages.py:219](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:219) — `FileUrl._media_type` (`alias=` + `exclude=True`)
- [messages.py:2129](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2129) — `provider_details` with `AliasChoices('provider_details', 'vendor_details')` (back-compat rename)
- [models/gemini.py:621](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/gemini.py:621) — `Annotated[bool, Field(alias='includeThoughts')]`

## 14. `dataclasses.replace(...)` (copy-on-write) — ~20 occ / 11 files

**The idiom:** streaming deltas are applied by `replace()`-ing the accumulator into a
fresh instance instead of mutating in place — keeps parts effectively immutable through
aggregation.

- [messages.py:2424](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2424) — `TextPartDelta.apply` → `replace(part, content=...)`
- [messages.py:2507](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2507) — `ToolCallPartDelta.apply` (chained `replace`)

---

# Paradigm III — Structured Async & Lifecycle

> *Goal:* deliver tokens/events the instant the model produces them, manage backend and
> tool resources deterministically, and thread run-scoped state through deep async call
> chains without adding a parameter to every function. Async generators do the streaming;
> async context managers do the lifecycle; `ContextVar` does the threading;
> `cached_property` pins per-instance cost.

## 15. Async context managers — 47 occ / 32 files

**The idiom:** every scoped resource or streaming session is an
`@asynccontextmanager` (or an `__aenter__`/`__aexit__` class) — `agent.iter()`,
`run_stream()`, model streaming, MCP transports, agent-level resource entry via
`AsyncExitStack`.

```python
@asynccontextmanager
async def iter(self, ...) -> AsyncIterator[AgentRun[AgentDepsT, OutputDataT]]:
    async with graph.iter(...) as run:
        yield AgentRun(run)
```

- [agent/\_\_init\_\_.py:1053](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/__init__.py:1053) — `Agent.iter`
- [agent/\_\_init\_\_.py:2852](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/__init__.py:2852) — agent `__aenter__`/resource entry
- [agent/abstract.py:653](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/abstract.py:653) — `run_stream`
- [\_agent_graph.py:606](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:606) — `ModelRequestNode.stream`; tool events at [1081](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1081)
- [providers/\_\_init\_\_.py:86](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/providers/__init__.py:86) — `__aenter__ -> Self`

## 16. Async generators (`async def … yield`, `AsyncIterator`) — 270 occ

**The idiom:** the whole execution pipeline is pull-based streaming — graph nodes,
text-delta debouncing, and UI event emission all `yield` as data arrives.

- [result.py:366](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/result.py:366) — `_stream_text_deltas` (debounced)
- [\_agent_graph.py:1101](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_agent_graph.py:1101) — tool-execution event stream
- [ui/_event_stream.py:310](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ui/_event_stream.py:310) — UI event dispatch generator

## 17. `ContextVar` — 22 occ / 11 files

**The idiom:** run-scoped state that must reach arbitrarily deep async frames without
being passed explicitly — the "current" `RunContext`, all of `agent.override()`'s
fields, and tool execution mode. Each is paired with a context manager that sets and
token-resets it.

```python
_CURRENT_RUN_CONTEXT: ContextVar[RunContext[Any] | None] = ContextVar(...)
self._override_deps: ContextVar[Option[AgentDepsT]] = ContextVar('_override_deps', default=None)
```

- [\_run_context.py:275](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:275) — `_CURRENT_RUN_CONTEXT` (+ `set_current_run_context` at [291](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_run_context.py:291))
- [agent/\_\_init\_\_.py:545](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/agent/__init__.py:545) — the `_override_*` ContextVar family
- [tool_manager.py:31](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tool_manager.py:31) — `_parallel_execution_mode_ctx_var`

## 18. `@cached_property` / `@cache` — ~51 occ / ~18 files

**The idiom:** pin per-instance derived data (tool dicts, model profile, parsed
signatures) computed once on first access; module-level `@cache` for global registries.

- [models/\_\_init\_\_.py:162](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/__init__.py:162) — `ModelRequestParameters.tool_defs`; `Model.profile` at [628](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/__init__.py:628)
- [tools.py:853](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/tools.py:853) — `ToolDefinition.function_signature`
- [models/\_\_init\_\_.py:76](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/models/__init__.py:76) — `@cache def known_model_names()`

---

# Paradigm IV — Dispatch & Evolution

> *Goal:* once data is modeled as closed discriminated unions (Paradigm II), branch on
> them *exhaustively* and safely; and because this is a library with hundreds of thousands
> of users, evolve the public API without ever breaking them.

## 19. Structural pattern matching (`match`/`case`) — ~21 occ / ~12 files

**The idiom:** dispatch on the closed union of part/event/message types — `match` over
`case TextPart() | ThinkingPart() | ToolCallPart()` replaces `isinstance` ladders and
pairs naturally with the discriminated unions of §9. Concentrated in the UI adapters
(translating internal parts to AG-UI / Vercel-AI event shapes) and provider response
mapping.

- [ui/_event_stream.py:310](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ui/_event_stream.py:310) — event dispatch (and part dispatch at [362](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ui/_event_stream.py:362))
- [ui/ag_ui/_adapter.py:312](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/ui/ag_ui/_adapter.py:312) — message-type dispatch
- [embeddings/bedrock.py:292](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/embeddings/bedrock.py:292) — `match self._version: case 1 | 2`

## 20. `@deprecated` — 71 occ / 26 files

**The idiom:** the [version policy](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/docs/version-policy.md) made executable — renamed
methods/classes stay functional behind `@deprecated` (and a `deprecated_callable_property`
variant) with a message pointing at the replacement. This is *why* the API can evolve
without churn.

- [result.py:532](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/result.py:532) — `StreamedRunResult.stream` → `stream_output`
- [mcp.py:1400](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/mcp.py:1400) — `MCPServerHTTP` → `MCPServerSSE`
- [usage.py:257](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/usage.py:257) — `Usage` → `RunUsage`
- [messages.py:2224](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/messages.py:2224) — `price` → `cost`

## Bonus — Sentinel objects (`UNSET`)

**The idiom:** distinguish "argument not given" from an explicit `None`, so
`agent.override(deps=None)` can mean "force deps to None" while omission means "leave it."
A singleton `Unset` + an `is_set` `TypeGuard` make it type-safe.

- [\_utils.py:252](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:252) — `class Unset` / `UNSET = Unset()`; `Option`/`is_set` guard at [261](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/_utils.py:261)
- [mcp.py:1982](vscode://file/Users/adamsohn/Projects/Temp/pydantic-ai/pydantic_ai_slim/pydantic_ai/mcp.py:1982) — local `_UNSET = object()` for timeout params

---

# The meta-pattern

Read top to bottom, the four paradigms form a pipeline, and each hands off to the next:

1. **Type-Level Programming** declares the *contracts* — `Agent[Deps, Output]` over an
   ABC-defined `Model`, with variance making it all compose.
2. **Declarative Data Modeling** declares the *data* that flows across those contracts as
   closed, discriminated, self-(de)serializing unions.
3. **Structured Async & Lifecycle** *moves* that data — streaming it through async
   generators and context managers, threading run-state via `ContextVar`.
4. **Dispatch & Evolution** *consumes* it — `match`/`case` over the closed unions — and
   `@deprecated` lets the whole edifice change shape over time without breaking users.

The throughline — and the reason the same handful of patterns recur with such
discipline — is the project's first commitment: **end-to-end type-safety with a
provider-agnostic surface.** The ABC/Protocol split, the contravariant/covariant deps
pair, the `Literal`-discriminated dataclass unions, and the `@deprecated` shims aren't
independent stylistic choices — they're four faces of that one requirement.
