# Lesson 05 — A bundled sound library + deep-link navigation (side-panel polish)

> Phase 4 widened the data to five cars. This lesson makes the **side panel a real control
> surface**: it ships a small **library of car sounds** *inside the extension* (stand-ins for
> recordings a tech would capture), plays them, and **"attaches" them through the same upload
> form** the file input used. It also adds a **car switcher** that drives the shop page by
> **deep-link URL** — *the buttons switch the page; the panel's values come from scraping that page.*
>
> ```
>  panel switcher ──chrome.tabs.update(?ro=2)──▶ fake site reloads to car 2
>        │                                              │  content script re-injects
>        │  ◀──────────── GET_RO (re-scrape) ───────────┘
>        ▼
>  🔊 Sound: ▶ play (chrome.runtime.getURL) · [Attach & analyze] ──FormData──▶ POST /sound/upload
> ```
>
> **HOW TO USE THIS LESSON.** Unlike the build lessons, this one documents a feature that's
> already in the tree — read it as the **recall reference** for four Chrome-extension patterns you
> hadn't hit yet: *packaged resources*, *blob → `FormData` upload*, *`chrome.tabs.update` URL
> navigation*, and *a switcher that survives an unloaded page*. Each section says **why**, then
> points at the real `file:line`.
>
> **The interview thread:** the real Detect Auto reads a page it doesn't own and drives an upload
> pipeline. This adds the two moves that make that feel native — *ship demo assets with the
> extension* and *deep-link the host page from the panel* — without coupling the panel to the page's
> internals (it still only **scrapes** for values).

---

## Substep 1 — Ship the clips as **packaged resources**

**Why:** the demo shouldn't depend on the user hunting a `.wav` on disk. The clips live *in the
extension*, so the panel can offer them directly — conceptually "the recordings already on file
for this car."

**The metadata** → [extension/src/shared/clips.ts](../../extension/src/shared/clips.ts): a
`Record<ro_number, ClipMeta[]>` mapping each RO to its clip(s) (`file`, `label`, `fault`), plus a
`clipsFor(roNumber)` helper. Keyed by `ro_number` because that's what the panel already scrapes —
the metadata rides the same key the rest of the panel uses.

**The files** → `extension/clips/*.wav`, copied into the build output by one line in
[vite.config.ts](../../extension/vite.config.ts)'s `closeBundle` (mirroring the icons copy):

```ts
const clips = resolve(__dirname, 'clips');
if (existsSync(clips)) cpSync(clips, resolve(__dirname, 'dist/clips'), { recursive: true });
```

> **The key idea — `chrome.runtime.getURL`.** A packaged file isn't at a normal path; it lives at
> `chrome-extension://<id>/clips/civic_brakes.wav`. `chrome.runtime.getURL('clips/x.wav')` builds
> that URL. Crucially, the **side panel is itself an extension page**, so it can load its own
> packaged resources directly — **no `web_accessible_resources` needed**. (That manifest key is only
> for exposing resources to a *web page or content script* — a different trust boundary.)

---

## Substep 2 — Play it, and **attach it through the existing upload form**

**Why:** reuse, not a new endpoint. The bundled clip should flow through the *same* `/sound/upload`
the manual `<input type="file">` used — so it stores a `Diagnosis` exactly as a real upload would.

**The player** is one element — packaged URL straight into `<audio>`:
```tsx
<audio controls src={chrome.runtime.getURL(clip.file)} style={{ width: '100%' }} />
```

**The attach** ([sidepanel/App.tsx](../../extension/src/sidepanel/App.tsx) `attachClip`) fetches the
packaged wav as a **blob**, wraps it in a `File`, and POSTs `FormData` — identical shape to a real
file pick:

```tsx
async function attachClip(clip: { file: string }, repairOrderId: number) {
  setBusy(true); setDiag(null);
  const blob = await fetch(chrome.runtime.getURL(clip.file)).then((r) => r.blob());
  const form = new FormData();
  form.append('file', new File([blob], clip.file.split('/').pop()!, { type: 'audio/wav' }));
  form.append('repair_order_id', String(repairOrderId));
  const res = await fetch('http://localhost:8000/sound/upload', { method: 'POST', body: form });
  setDiag(await res.json());
  setBusy(false);
}
```

> **The move worth keeping:** *fetch a URL → `.blob()` → `new File([blob], name) → FormData`*. Any
> bytes the browser can reach (a packaged asset, a remote URL, a canvas) become an "uploaded file"
> this way — no `<input type="file">` required. The server can't tell the difference, which is the
> point: one upload path, two sources.

**Manifest gotcha that bit us:** the panel's POST to `:8000` only works because the extension holds
`http://localhost:8000/*` in `host_permissions`. A stray `:8000/8` typo silently blocked every
upload — the exact failure mode Lesson 02 flagged. See
[manifest.json](../../extension/manifest.json) `host_permissions`; double-check the `/*`.

---

## Substep 3 — A car switcher that **survives an unloaded page**

**Why:** the panel needs a roster of cars to switch between — and it must show **even when no shop
page is open**, so you can navigate *to* a car from a blank tab.

The roster comes from the backend, not the scrape, so it's independent of what's on screen:
```tsx
useEffect(() => {
  fetch('http://localhost:8000/repair-orders').then((r) => r.json()).then(setCars).catch(() => {});
}, []);
```

**The structural lesson — don't early-return the whole panel.** The Phase-1/2/3 panel bailed with
`if (!ro) return …`, which would also hide the switcher. Instead, render the **switcher always**, and
make only the **RO section** conditional:

```tsx
return (
  <div>
    <div>{cars.map((c) => <button key={c.id} onClick={() => goTo(c.id)}>…</button>)}</div>
    {!ro
      ? <p>{error ?? 'Reading the page…'} Pick a car above to open it.</p>
      : <>{/* RO header, inspection, sound, agent — all the ro.* JSX */}</>}
  </div>
);
```

> Two things this buys you. **(1)** The buttons are reachable from any tab — the entry point into the
> whole flow. **(2)** TypeScript **narrows `ro` to non-null inside the `:` branch**, so every `ro.id`
> / `ro.roNumber` type-checks without a guard — the ternary *is* the narrowing. (This is the same
> Rules-of-Hooks discipline as Phase 4: all hooks already ran above the `return`, so moving the
> *branch* into JSX changes nothing about hook order.)

---

## Substep 4 — Deep-link navigation: the panel **drives the page by URL**

**Why:** clicking a car in the panel should change the car on the shop page — and your refinement
was the elegant version: **navigate by URL, take the values from the page.** No DOM-button-clicking
hacks, no React state bridge — a real deep-link the extension points the tab at.

**Page side** ([fake-site/src/App.tsx](../../fake-site/src/App.tsx)) — read `?ro=` on load, keep the
URL in sync on switch:
```tsx
const [roId, setRoId] = useState(() => Number(new URLSearchParams(window.location.search).get('ro')) || 1);
// …switcher onClick:
onClick={() => { setRoId(s.id); window.history.pushState(null, '', `?ro=${s.id}`); }}
```

**Panel side** ([sidepanel/App.tsx](../../extension/src/sidepanel/App.tsx) `goTo`) — point the active
tab at the deep link, then **poll the reloaded page** until its content script reports the requested
car, and take *those* values:
```tsx
async function goTo(roId: number) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) return;
  const tabId = tab.id;
  setDiag(null); dispatch({ type: 'reset' });           // old car's diagnosis/turn don't carry over
  await chrome.tabs.update(tabId, { url: `http://localhost:5173/?ro=${roId}` });
  const started = Date.now();
  const poll = async () => {
    try {
      const scraped = await chrome.tabs.sendMessage(tabId, { type: 'GET_RO' });
      if (scraped && scraped.id === roId) { setError(null); setRo(scraped); return; }
    } catch { /* content script not re-injected yet after the reload */ }
    if (Date.now() - started < 3000) setTimeout(poll, 200);
  };
  setTimeout(poll, 300);
}
```

> **Why poll instead of fire-and-forget.** `chrome.tabs.update` triggers a **full reload**, so the
> content script is briefly gone — `sendMessage` *throws* until it re-injects at `document_idle`.
> The poll absorbs that race: retry every 200ms, and only accept the scrape **once `scraped.id`
> matches the requested car** (so a stale pre-reload answer never sticks). It's the same
> "wait for the world to be ready, then read it" instinct as the `waitForElement` SPA-timing pattern.
>
> **Why `tabs.update` needs `tabs` permission.** Navigating a tab's URL is a privileged action;
> add `"tabs"` to `permissions` in [manifest.json](../../extension/manifest.json). (Querying the
> active tab and messaging it already worked via host permission; *changing its URL* is the new
> capability.)

**The architecture line to say out loud:** *the panel drives the page through a public URL contract
(`?ro=`), and reads back only by scraping the rendered DOM — it never reaches into the page's React
internals.* Loose coupling in both directions: the page could be rebuilt in any framework and the
panel wouldn't care, as long as `?ro=` deep-links and the `data-field` markup stays.

---

## Done when…

From a blank tab you can open the panel, see the **five car buttons**, click one → the shop page
**deep-links and loads** that car → the panel **re-scrapes** and shows it → its **bundled clip plays**
and **"Attach & analyze"** runs the same diagnosis pipeline as a manual upload. Switch cars and it all
reflows.

## Recall card / rust spots

- 🧩 **Packaged resources:** `chrome.runtime.getURL('clips/x.wav')` → a `chrome-extension://` URL.
  The side panel (an extension page) loads its own resources **without** `web_accessible_resources`;
  that key is only for exposing them to web pages / content scripts.
- 🧩 **Bundle step:** non-code assets must be **copied into `dist/`** (a `closeBundle` `cpSync`, like
  icons) or the packaged URL 404s. Rebuild + reload after adding files.
- 🔁 **URL → file upload:** `fetch(url).then(r=>r.blob())` → `new File([blob], name)` → `FormData`.
  Turns any reachable bytes into an "uploaded file" through the existing endpoint — no `<input>`.
- 🧩 **`host_permissions` is load-bearing:** the panel's cross-origin POST to the API needs
  `http://localhost:8000/*`; a malformed pattern (`/8`) silently blocks it. Mind the `/*`.
- 🧩 **`chrome.tabs.update({url})` = navigation,** which **reloads** the page and drops the content
  script briefly → **poll `GET_RO`** until `scraped.id` matches, don't assume one round-trip. Needs
  the **`tabs`** permission.
- ⚛️ **Don't early-return the whole panel.** Render the page-independent UI (the switcher) always;
  make only the data-dependent section conditional. The `{!ro ? … : …}` ternary also **narrows `ro`**
  so the content branch type-checks with no guard.
- ⚛️ **Reset per-car state on switch** (`setDiag(null)`, `dispatch({type:'reset'})`) — a previous
  car's diagnosis or half-streamed question must not bleed into the next.
- 🔗 **Loose coupling both ways:** drive the page through a **URL contract** (`?ro=`), read it back by
  **scraping** (`data-field`). Never reach into the page's framework state.
- 🏗️ **Build env:** the extension build needs your **nvm Node** (the rollup native binary isn't
  resolvable under the other Node on PATH) — `nvm use 24 && pnpm --filter extension build`, then ↻
  reload in `chrome://extensions`.

---

*This closes the Phase-4 arc (wide data + a native-feeling panel). The remaining **Phase 5** proper —
the multi-turn agent workflow converging to a typed, **priced** `Recommendation` — is still open: turn
the single grounded turn from Lesson 03 into a bounded state machine across 2–3 questions, now able to
cite the maintenance gap and the sound diagnosis this panel produces.*
