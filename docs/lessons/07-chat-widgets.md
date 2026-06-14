# Lesson 07 — A professional AI chat in the side panel with assistant-ui (Phase 5, frontend)

> Lesson 06 streams a **bounded, typed workflow** (`Question | RecommendationCard`) over SSE. This
> lesson renders it as a **polished chat** using **[assistant-ui](https://www.assistant-ui.com/)** —
> the leading open-source React chat library — with an **external-store runtime** wired to *our*
> backend and **generative-UI components** for the question chips and the priced recommendation card.
>
> ```
>  our SSE (token / choices / recommendation) ─▶ our message store ─▶ useExternalStoreRuntime
>                                                                          │
>                                          AssistantRuntimeProvider ▸ <Thread/>  (shadcn theme)
>                                                                          │
>                                       generative-UI: our turn `kind` ─▶ our React widget
> ```
>
> **HOW TO USE THIS LESSON.** assistant-ui moves fast and is **mid-migration on its tool/generative-UI
> API** — so this lesson pins the **stable seams** (the external-store runtime signature, the
> Tailwind setup, your own widget components) and **links the live docs** for the one evolving call.
> Build the extension and reload after. Confirm against [the assistant-ui docs](https://www.assistant-ui.com/docs)
> as you go — treat the generative-UI registration as "wire my component to my turn kind," however the
> current version spells it.
>
> **Why a library, not hand-rolled:** the chat *chrome* — bubbles, autoscroll, composer, typing,
> theming, accessibility — is solved, boring, and easy to get subtly wrong. assistant-ui gives it for
> free and lets us drop our **own** widgets into the stream. We spend our effort on the part that's
> ours: the grounded turns.

---

## Substep 1 — Add assistant-ui + Tailwind to the extension

**Why:** assistant-ui's polished look is a **shadcn/ui (Tailwind)** theme. The extension is a plain
Vite app today, so we add Tailwind to its build. This is the real setup cost of "professional out of
the box."

```sh
pnpm --filter extension add @assistant-ui/react
pnpm --filter extension add -D tailwindcss @tailwindcss/vite
```
> assistant-ui ships its primitives in `@assistant-ui/react`; the styled shadcn components are added
> per the [getting-started guide](https://www.assistant-ui.com/docs) (a CLI scaffolds them). Tailwind
> v4 wires into Vite via `@tailwindcss/vite` — no PostCSS config needed.

Wire Tailwind into the **side-panel** build:
- add the plugin in [vite.config.ts](../../extension/vite.config.ts): `import tailwind from '@tailwindcss/vite'` → `plugins: [react(), tailwind(), { name: 'extension-bundle', … }]`
- create `extension/src/sidepanel/index.css` with `@import "tailwindcss";` (+ the assistant-ui theme import the docs specify)
- import it once in [sidepanel/main.tsx](../../extension/src/sidepanel/main.tsx): `import './index.css';`

**✓ CHECKPOINT:** `nvm use 24 && pnpm --filter extension build` succeeds and `dist/assets/*.css` now
contains Tailwind utilities. (A bare `className="p-4 rounded-xl border"` on a panel element should
visibly style after reload.)

---

## Substep 2 — One message store, fed by our SSE

**Why:** assistant-ui's **external-store runtime** lets us keep our **own** message state and just hand
it over to render. So our Lesson-03 SSE reader stays — it now appends to a `messages` array instead of
a bespoke reducer. Each turn becomes one assistant message carrying a **typed part** (`question` or
`recommendation`) we'll render ourselves.

```tsx
type Choice = { id: string; label: string };
type Job = { job: string; reason: string; severity: string; price: number };

// our app-level message shape (not assistant-ui's — we convert in Substep 3)
type Msg =
  | { role: 'assistant'; kind: 'question'; text: string; choices: Choice[]; picked: string | null }
  | { role: 'assistant'; kind: 'recommendation'; summary: string; jobs: Job[]; total: number }
  | { role: 'user'; text: string };
```

The turn runner — POST to the **session** route from Lesson 06, parse SSE, build one `Msg`, append it:
```tsx
async function runTurn(sessionId: number, answer: string | null) {
  setRunning(true);
  const res = await fetch(`http://localhost:8000/chat/${sessionId}/turn`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ answer }),
  });
  const reader = res.body!.getReader();
  const dec = new TextDecoder();
  let buf = '', text = '', draft: Partial<Msg> = {};
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const frames = buf.split('\n\n'); buf = frames.pop() ?? '';
      for (const f of frames) {
        if (!f.startsWith('data: ')) continue;
        const a = JSON.parse(f.slice(6));
        if (a.type === 'token') text += a.text;
        if (a.type === 'choices') draft = { role: 'assistant', kind: 'question', text, choices: a.choices, picked: null };
        if (a.type === 'recommendation') draft = { role: 'assistant', kind: 'recommendation', summary: text, jobs: a.jobs, total: a.total };
      }
    }
    setMessages((m) => [...m, draft as Msg]);     // commit the finished turn
  } finally {
    setRunning(false);
  }
}
```

> Same SSE machinery as Phase 3 — only the **destination** changed: instead of a hand-rolled reducer,
> each completed turn is appended to a `messages` array that assistant-ui will render. The wire
> protocol from Lesson 06 (`token`/`choices`/`recommendation`) maps straight onto our `Msg` union.

---

## Substep 3 — The external-store runtime + the chat shell

**Why:** this is the verified, stable assistant-ui seam. `useExternalStoreRuntime` adapts *our*
`messages` into the chat; `<Thread/>` renders the professional UI; `onNew` feeds user input back to
the workflow.

```tsx
import { useExternalStoreRuntime, AssistantRuntimeProvider, ThreadPrimitive } from '@assistant-ui/react';

const runtime = useExternalStoreRuntime({
  messages,
  isRunning: running,
  // map OUR Msg → assistant-ui's message shape; our widgets render the assistant parts (Substep 4)
  convertMessage: (m: Msg) => ({
    role: m.role,
    content: m.role === 'user'
      ? [{ type: 'text', text: m.text }]
      : [{ type: 'text', text: m.kind === 'question' ? m.text : m.summary }],
    // attach our typed payload so the widget layer can pick it up:
    metadata: { custom: m },
  }),
  // a user "message" here is a picked choice id (or free text) → advance the workflow
  onNew: async (msg) => {
    const answer = msg.content.map((p: any) => p.text).join('');
    setMessages((cur) => [...cur, { role: 'user', text: answer }]);
    await runTurn(sessionId, answer);
  },
});

return (
  <AssistantRuntimeProvider runtime={runtime}>
    <ThreadPrimitive.Root /* shadcn <Thread/> in the scaffolded version */>
      {/* messages + composer render here */}
    </ThreadPrimitive.Root>
  </AssistantRuntimeProvider>
);
```

> The four params you must provide are **`messages`, `convertMessage`, `onNew`, `isRunning`** (the rest
> — `onEdit`, `onReload`, `onCancel` — light up optional UI). `metadata.custom` is how we smuggle our
> typed turn (`question`/`recommendation`) through to the widget renderer. The styled `<Thread/>` (with
> bubbles, autoscroll, composer, typing dots) comes from the scaffolded shadcn component — use that
> instead of raw primitives for the finished look.

---

## Substep 4 — Generative UI: render our turns as widgets

**Why:** the payoff. A `question` renders as **choice chips**; a `recommendation` renders as a **priced
card** — *inside* the chat. These are plain React components; assistant-ui's job is just to call them
for the matching assistant content.

> ⚠️ **This is the evolving API.** assistant-ui is migrating its tool/generative-UI surface
> (`makeAssistantToolUI` → newer `Tools()` / `MessagePrimitive` generative-UI patterns). The **seam is
> stable** — *"map a typed turn to a component"* — but the exact registration call changes by version.
> Follow the current [Generative UI docs](https://www.assistant-ui.com/docs/tools/generative-ui) for
> the wiring; the **components below are what you plug in**, unchanged.

The widgets (yours, framework-agnostic):
```tsx
function QuestionWidget({ msg, onPick }: { msg: Extract<Msg, { kind: 'question' }>; onPick: (id: string) => void }) {
  return (
    <div className="space-y-2">
      <p className="text-sm">{msg.text}</p>
      <div className="flex flex-col gap-2">
        {msg.choices.map((c) => (
          <button key={c.id} onClick={() => onPick(c.id)} disabled={msg.picked !== null}
            className={`rounded-lg border px-3 py-2 text-left text-sm transition
              ${msg.picked === c.id ? 'border-primary bg-primary/10 font-medium' : 'hover:bg-muted'}`}>
            {c.label}
          </button>
        ))}
      </div>
    </div>
  );
}

function RecommendationCard({ msg }: { msg: Extract<Msg, { kind: 'recommendation' }> }) {
  return (
    <div className="rounded-xl border bg-card p-4 shadow-sm space-y-3">
      <p className="text-sm">{msg.summary}</p>
      <ul className="space-y-1.5">
        {msg.jobs.map((j, i) => (
          <li key={i} className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2">
              <span className={`h-2 w-2 rounded-full ${j.severity === 'red' ? 'bg-red-500' : 'bg-amber-500'}`} />
              <strong>{j.job}</strong> <span className="text-muted-foreground">— {j.reason}</span>
            </span>
            <span className="tabular-nums">${j.price.toFixed(0)}</span>
          </li>
        ))}
      </ul>
      <div className="flex justify-between border-t pt-2 text-sm font-semibold">
        <span>Estimated total</span><span className="tabular-nums">${msg.total.toFixed(0)}</span>
      </div>
    </div>
  );
}
```

You hook these in at the message-content layer (pull our turn off `metadata.custom`, switch on `kind`):
```tsx
// inside the Thread's assistant-message renderer:
const turn = message.metadata?.custom as Msg;
if (turn?.kind === 'question')       return <QuestionWidget msg={turn} onPick={(id) => onNew(id)} />;
if (turn?.kind === 'recommendation') return <RecommendationCard msg={turn} />;
// else fall back to the default text bubble
```

> **The generative-UI idea in one line:** the assistant message carries a **typed `kind`**, and `kind`
> selects the component. Add a backend turn type → add a widget → register it. That's the architecture,
> and it's exactly what every "AI chat with widgets" product does (see Lesson 06's pitch).

---

## Substep 5 — Start, reset, polish

- **Start the session:** on first open (and on car switch), POST `/chat/sessions {repair_order_id: ro.id}`,
  store the `session_id`, then `runTurn(sessionId, null)` to stream the first question.
- **Reset on car switch:** your Phase-4 `goTo` already fires a reset — clear `messages` + `sessionId`
  there so each car is a fresh conversation.
- **Pick → advance:** `onPick(id)` marks the question answered and calls `onNew(id)` (→ `runTurn`).
- **Theme:** the scaffolded shadcn `<Thread/>` gives bubbles, autoscroll, a composer, and a typing
  indicator (driven by `isRunning`). Set the side panel width comfortably and you have a real assistant.

**✓ CHECKPOINT (the finished demo):** on the fake site, open the panel → **Attach & analyze** a clip →
the chat **streams a grounded question** as a styled assistant bubble with **choice chips** → answer
two → a **priced recommendation card** renders in-thread. Switch cars → fresh chat. It looks and feels
like a production AI assistant.

---

## Phase 5 is done when…

The side panel is a **professional AI chat**: grounded questions you answer by clicking, converging on
a **typed, priced recommendation card**, rendered by **assistant-ui** with our **own generative-UI
widgets**, driven by a **resumable `pydantic-graph` workflow** with server-side state. That is the
"we re-architected the AI" deliverable — and it's built on the same libraries real products use.

## The interview narrative (write this half-page, rehearse it)

> *"They were unhappy with a free-text chatbot, so I rebuilt the domain as a **bounded, grounded, typed
> workflow with a generative-UI chat.** The backend is a **`pydantic-graph`** — typed nodes, server-side
> state in `chat_session`, so it's **resumable and auditable**, not an `if/else` in a route. The agent
> receives three **grounded** inputs — the audio fault read, the red inspection findings, and the
> overdue-maintenance gap — and emits **typed turns**: a multiple-choice `Question` while it narrows,
> then a `RecommendationCard`. The front end is **assistant-ui** with an **external-store runtime** over
> my own SSE, and the turns render as **generative-UI widgets** — choice chips, a priced card. Crucially
> the LLM **runs the conversation but doesn't invent the verdict**: the recommendation and pricing are
> **computed** from the grounded data, so it can't hallucinate a quote, every turn is renderable, and
> each step is auditable."*

Four beats, out loud: **graph workflow + server state · grounded typed turns · generative-UI widgets ·
computed (not generated) recommendation.** Then the honest edges (out of scope, on purpose): real
pricing sources, auth, the Tekmetric sync, full mid-graph persistence — *"I know where the seams are."*

## Recall card / rust spots

- ⚛️ **external-store runtime** is the stable seam: provide `messages` + `convertMessage` + `onNew` +
  `isRunning`; keep your own SSE pipeline. Don't rewrite the backend to a vendor protocol.
- ⚛️ **generative UI = typed turn `kind` → your component.** The registration call is the part that
  drifts between assistant-ui versions — follow the live docs; your widgets don't change.
- ⚛️ smuggle the typed payload through `metadata.custom` so the widget layer can switch on `kind`.
- 🧩 assistant-ui's polish needs **Tailwind** in the extension's Vite build — that's the real setup cost
  of "professional out of the box."
- ⚛️ **session lifecycle:** create a `chat_session` per car, `runTurn(null)` to open, reset `messages` +
  `sessionId` on car switch.
- 🗣️ rehearse the four-beat pitch; *computed-not-generated* + *resumable graph* are the senior lines.

---

*That's the build: scrape an RO → attach a car sound → grounded diagnosis → a professional, typed,
generative-UI chat → a priced recommendation — for any of the five cars, on a resumable graph workflow.
What's left is **rehearsal**: run the [Master Plan's six-step demo](../plan/00-MASTER-PLAN.md) on two
cars until it's smooth, and write the half-page above in your own words.*
