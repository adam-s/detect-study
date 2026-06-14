import { useEffect, useRef, useState } from 'react';
import type { ScrapedRO } from '../shared/types';
import { clipsFor } from '../shared/clips';

type Cause = { part: string; p: number; note: string };
type Car = { id: number; ro_number: string; vehicle: { year: number; make: string; model: string } };
type Choice = { id: string; label: string };
type Clip = { file: string; label: string };
type EstPart = {
  part: string; position: string; quantity: number;
  price_low: number; price_high: number;
  image: string | null; napa_title: string | null; pid: string | null;
};
type Estimate = {
  operation: string; labor_low: number; labor_high: number;
  total_low: number; total_high: number; parts: EstPart[];
};

// one entry in the chat transcript — discriminated on `kind`/`role`
type ChatMsg =
  | { role: 'assistant'; kind: 'sound'; clip: Clip | null }
  | { role: 'assistant'; kind: 'diagnosis'; verdict: string; faultP: number; causes: Cause[] }
  | { role: 'assistant'; kind: 'question'; text: string; choices: Choice[]; picked: string | null }
  | { role: 'assistant'; kind: 'recommendation'; summary: string; estimate: Estimate | null }
  | { role: 'user'; text: string };

const API = 'http://localhost:8000';
const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };
const money = (n: number) => '$' + Math.round(n).toLocaleString();
const range = (lo: number, hi: number) => (lo === hi ? money(lo) : `${money(lo)}–${money(hi)}`);

export function App() {
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cars, setCars] = useState<Car[]>([]);
  const [tab, setTab] = useState<'vehicle' | 'assistant'>('assistant');

  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [chatBusy, setChatBusy] = useState(false);
  const [draft, setDraft] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  // start a fresh request, cancelling any in-flight one
  function newAbort(): AbortSignal {
    abortRef.current?.abort();
    const ac = new AbortController();
    abortRef.current = ac;
    return ac.signal;
  }

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [t] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!t?.id) return setError('No active tab.');
      try {
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(t.id, { type: 'GET_RO' });
        if (!cancelled) scraped ? setRo(scraped) : setError('No repair order on this page.');
      } catch {
        if (!cancelled) setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      }
    })();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    fetch(`${API}/repair-orders`).then((r) => r.json()).then(setCars).catch(() => {});
  }, []);

  // Keep refs to the latest ro/resetChat so the message listener below can be
  // registered once yet always see current values (no stale closures).
  const roRef = useRef(ro);
  roRef.current = ro;
  const resetChatRef = useRef(() => {});

  // Follow the page: when the user navigates the fake site to another RO — by typing
  // ?ro=N in the address bar or clicking an in-page nav button — the content script
  // broadcasts RO_CHANGED. Adopt the new car and reset the chat, just like the dropdown.
  useEffect(() => {
    const onMsg = (msg: { type?: string; ro?: ScrapedRO }) => {
      if (msg?.type !== 'RO_CHANGED' || !msg.ro) return;
      if (msg.ro.id === roRef.current?.id) return; // already showing this car
      resetChatRef.current();
      setError(null);
      setRo(msg.ro);
    };
    chrome.runtime.onMessage.addListener(onMsg);
    return () => chrome.runtime.onMessage.removeListener(onMsg);
  }, []);

  // open the chat with the sound step once a car is loaded
  useEffect(() => {
    if (ro && messages.length === 0) {
      const clips = clipsFor(ro.roNumber);
      setMessages([{ role: 'assistant', kind: 'sound', clip: clips[0] ?? null }]);
    }
  }, [ro, messages.length]);

  useEffect(() => {
    if (tab === 'assistant') bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, chatBusy, tab]);

  // stop the agent + reset the chat (on car switch)
  function resetChat() {
    abortRef.current?.abort();            // stop any in-flight agent stream client-side
    abortRef.current = null;
    if (sessionId != null) fetch(`${API}/chat/${sessionId}/cancel`, { method: 'POST' }).catch(() => {}); // reset server-side
    setSessionId(null);
    setMessages([]);
    setChatBusy(false);
    setDraft('');
  }
  resetChatRef.current = resetChat;

  async function goTo(roId: number) {
    const [t] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!t?.id) return;
    const tabId = t.id;
    resetChat();
    await chrome.tabs.update(tabId, { url: `http://localhost:5173/?ro=${roId}` });
    const started = Date.now();
    const poll = async () => {
      try {
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(tabId, { type: 'GET_RO' });
        if (scraped && scraped.id === roId) { setError(null); setRo(scraped); return; }
      } catch { /* content script not re-injected yet */ }
      if (Date.now() - started < 3000) setTimeout(poll, 200);
    };
    setTimeout(poll, 300);
  }

  // ── chat ──────────────────────────────────────────────────────────────────
  async function runTurn(sid: number, answer: string | null, signal: AbortSignal) {
    setChatBusy(true);
    let pending: ChatMsg | null = null;
    try {
      const res = await fetch(`${API}/chat/${sid}/turn`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answer }), signal,
      });
      const reader = res.body!.getReader();
      const dec = new TextDecoder();
      let buf = '', text = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const frames = buf.split('\n\n');
        buf = frames.pop() ?? '';
        for (const f of frames) {
          if (!f.startsWith('data: ')) continue;
          const a = JSON.parse(f.slice(6));
          if (a.type === 'token') text += a.text;
          else if (a.type === 'choices')
            pending = { role: 'assistant', kind: 'question', text: text.trim(), choices: a.choices, picked: null };
          else if (a.type === 'recommendation')
            pending = { role: 'assistant', kind: 'recommendation', summary: text.trim(), estimate: a.estimate ?? null };
        }
      }
      if (pending) setMessages((m) => [...m, pending!]);
    } catch (e: any) {
      if (e?.name !== 'AbortError') console.error('chat turn failed', e); // aborted on switch → ignore
    } finally {
      setChatBusy(false);
    }
  }

  // upload a sound (bundled clip OR the user's own file) → diagnosis card → start the session
  async function analyzeAndStart(file: File, userLabel: string) {
    if (!ro || chatBusy) return;
    const signal = newAbort();
    setChatBusy(true);
    setMessages((m) => [...m, { role: 'user', text: userLabel }]);
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('repair_order_id', String(ro.id));
      const d = await fetch(`${API}/sound/upload`, { method: 'POST', body: form, signal }).then((r) => r.json());
      setMessages((m) => [...m, { role: 'assistant', kind: 'diagnosis', verdict: d.verdict, faultP: d.fault_probability, causes: d.top_causes }]);
      const { session_id } = await fetch(`${API}/chat/sessions`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repair_order_id: ro.id }), signal,
      }).then((r) => r.json());
      setSessionId(session_id);
      await runTurn(session_id, null, signal);
    } catch {
      setChatBusy(false); // aborted or failed before runTurn settled
    }
  }

  async function analyzeClip(clip: Clip) {
    const blob = await fetch(chrome.runtime.getURL(clip.file)).then((r) => r.blob());
    const file = new File([blob], clip.file.split('/').pop()!, { type: 'audio/wav' });
    analyzeAndStart(file, `▶ ${clip.label}`);
  }

  function onUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) analyzeAndStart(f, `⬆ ${f.name}`);
  }

  function pick(choiceId: string, label: string) {
    if (sessionId == null || chatBusy) return;
    setMessages((m) => [
      ...m.map((msg) =>
        msg.role === 'assistant' && msg.kind === 'question' && msg.picked === null ? { ...msg, picked: choiceId } : msg,
      ),
      { role: 'user', text: label },
    ]);
    runTurn(sessionId, choiceId, newAbort());
  }

  function sendText() {
    const t = draft.trim();
    if (!t || sessionId == null || chatBusy) return;
    setDraft('');
    setMessages((m) => [...m, { role: 'user', text: t }]);
    runTurn(sessionId, t, newAbort());
  }

  return (
    <div className="flex h-full flex-col text-[13px] text-gray-800" style={{ fontFamily: 'system-ui' }}>
      <header className="border-b border-gray-200 px-3 pt-3">
        <select
          value={ro?.id ?? ''}
          onChange={(e) => goTo(Number(e.target.value))}
          className="mb-2 w-full rounded-md border border-gray-300 bg-white px-2 py-1.5 text-[13px]"
        >
          {!ro && <option value="">Select a car…</option>}
          {cars.map((c) => (
            <option key={c.id} value={c.id}>
              {c.vehicle.year} {c.vehicle.make} {c.vehicle.model}
            </option>
          ))}
        </select>
        <div className="flex gap-1">
          {(['assistant', 'vehicle'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`flex-1 rounded-t-md px-3 py-1.5 text-[13px] font-medium ${
                tab === t ? 'border-b-2 border-blue-600 text-blue-700' : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {t === 'assistant' ? 'Assistant' : 'Vehicle'}
            </button>
          ))}
        </div>
      </header>

      <main className="flex-1 overflow-y-auto px-3 py-3">
        {!ro ? (
          <p className="text-gray-500">
            {error ?? 'Reading the page…'}
            {cars.length > 0 ? ' Pick a car above to open it.' : ''}
          </p>
        ) : tab === 'vehicle' ? (
          <div>
            <h2 className="text-base font-semibold">{ro.roNumber}</h2>
            <p className="text-gray-600">
              {ro.vehicle.year} {ro.vehicle.make} {ro.vehicle.model} · {ro.vehicle.mileage.toLocaleString()} mi
            </p>
            <p className="italic text-gray-500">“{ro.concern}”</p>
            <h3 className="mt-3 font-semibold">Inspection</h3>
            <ul className="m-0 list-none p-0">
              {ro.items.map((it, i) => (
                <li key={i} style={{ borderLeft: `4px solid ${COLOR[it.severity]}` }} className="my-1 px-2 py-1">
                  <strong>{it.group}</strong> — {it.name} <em className="text-gray-500">({it.note})</em>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {messages.map((m, i) => {
              const last = i === messages.length - 1;
              if (m.role === 'user')
                return (
                  <div key={i} className="ml-auto max-w-[85%] rounded-2xl bg-blue-600 px-3 py-1.5 text-white">
                    {m.text}
                  </div>
                );

              if (m.kind === 'sound') {
                const active = last && !chatBusy;
                return (
                  <div key={i} className="rounded-xl border border-gray-200 bg-white p-3 shadow-sm">
                    <p className="mb-2 font-medium">Let’s start with the sound.</p>
                    {m.clip && (
                      <div className="mb-2">
                        <div className="mb-1 text-[12px] text-gray-500">{m.clip.label}</div>
                        <audio controls src={chrome.runtime.getURL(m.clip.file)} className="w-full" />
                      </div>
                    )}
                    <div className="flex flex-col gap-2">
                      {m.clip && (
                        <button
                          onClick={() => analyzeClip(m.clip!)}
                          disabled={!active}
                          className="rounded-lg bg-blue-600 px-3 py-2 font-medium text-white transition hover:bg-blue-700 disabled:opacity-40"
                        >
                          Analyze this sound
                        </button>
                      )}
                      <label
                        className={`flex items-center justify-center gap-2 rounded-lg border border-dashed px-3 py-2 text-center ${
                          active
                            ? 'cursor-pointer border-gray-300 text-gray-600 hover:border-blue-400 hover:bg-blue-50/40'
                            : 'border-gray-200 text-gray-300'
                        }`}
                      >
                        <span aria-hidden>⬆</span>
                        {m.clip ? 'or upload your own recording' : 'Upload a recording'}
                        <input type="file" accept="audio/*,.wav" className="hidden" disabled={!active} onChange={onUpload} />
                      </label>
                    </div>
                  </div>
                );
              }

              if (m.kind === 'diagnosis')
                return (
                  <div key={i} className="rounded-xl border border-gray-200 bg-white p-3 shadow-sm">
                    <p className="mb-2">
                      <span className="font-semibold">{m.verdict}</span>
                      <span className="text-gray-500"> · fault {Math.round(m.faultP * 100)}%</span>
                    </p>
                    <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
                      {m.causes.slice(0, 3).map((c, k) => (
                        <li key={k} className="flex items-center gap-2">
                          <span className="h-1.5 shrink-0 rounded-full bg-blue-500" style={{ width: `${Math.max(8, c.p * 90)}px` }} />
                          <span className="font-medium capitalize">{c.part.replace('_', ' ')}</span>
                          <span className="text-[12px] text-gray-400">{Math.round(c.p * 100)}%</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                );

              if (m.kind === 'question')
                return (
                  <div key={i} className="rounded-xl border border-gray-200 bg-white p-3 shadow-sm">
                    <p className="mb-2 font-medium">{m.text}</p>
                    <div className="flex flex-col gap-1.5">
                      {m.choices.map((c) => {
                        const active = last && m.picked === null && !chatBusy;
                        return (
                          <button
                            key={c.id}
                            onClick={() => pick(c.id, c.label)}
                            disabled={!active}
                            className={`rounded-lg border px-3 py-2 text-left transition ${
                              m.picked === c.id
                                ? 'border-blue-500 bg-blue-50 font-medium text-blue-800'
                                : active
                                  ? 'border-gray-300 hover:border-blue-400 hover:bg-blue-50/40'
                                  : 'border-gray-200 text-gray-400'
                            }`}
                          >
                            {c.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                );

              // recommendation — the real RepairPal estimate with NAPA parts + photos
              const est = m.estimate;
              return (
                <div key={i} className="rounded-xl border border-gray-200 bg-white p-3 shadow-sm">
                  <p className="mb-2">{m.summary}</p>
                  {est && (
                    <>
                      <div className="mb-3 rounded-lg bg-blue-50 px-3 py-2">
                        <div className="text-[12px] text-gray-500">{est.operation}</div>
                        <div className="text-base font-semibold text-blue-800">{range(est.total_low, est.total_high)}</div>
                      </div>
                      <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
                        {est.parts.map((p, k) => (
                          <li key={k} className="flex items-center gap-2.5">
                            {p.image ? (
                              <img
                                src={`${API}/parts/${p.image}`}
                                alt={p.part}
                                className="h-11 w-11 shrink-0 rounded-md border border-gray-200 bg-white object-contain"
                              />
                            ) : (
                              <div className="h-11 w-11 shrink-0 rounded-md border border-dashed border-gray-200" />
                            )}
                            <span className="flex-1 leading-tight">
                              <span className="font-medium">
                                {p.quantity}× {p.part}
                                {p.position ? <span className="font-normal text-gray-400"> · {p.position}</span> : null}
                              </span>
                              {p.napa_title && <span className="block text-[12px] text-gray-500">{p.napa_title}</span>}
                            </span>
                            <span className="shrink-0 tabular-nums text-[12px] text-gray-700">{range(p.price_low, p.price_high)}</span>
                          </li>
                        ))}
                      </ul>
                      <div className="mt-3 flex justify-between border-t border-gray-200 pt-2 text-[12px] text-gray-500">
                        <span>Labor</span>
                        <span className="tabular-nums">{range(est.labor_low, est.labor_high)}</span>
                      </div>
                    </>
                  )}
                </div>
              );
            })}

            {chatBusy && (
              <div className="flex gap-1 px-1 text-gray-400">
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.2s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.1s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400" />
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </main>

      {tab === 'assistant' && ro && (
        <footer className="border-t border-gray-200 p-2">
          <form onSubmit={(e) => { e.preventDefault(); sendText(); }} className="flex items-center gap-2">
            <input
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              disabled={sessionId == null || chatBusy}
              placeholder={sessionId == null ? 'Analyze a sound to begin…' : 'Type a message…'}
              className="flex-1 rounded-full border border-gray-300 px-3 py-1.5 text-[13px] outline-none focus:border-blue-400 disabled:bg-gray-50 disabled:text-gray-400"
            />
            <button
              type="submit"
              disabled={sessionId == null || chatBusy || !draft.trim()}
              className="rounded-full bg-blue-600 px-3.5 py-1.5 font-medium text-white transition hover:bg-blue-700 disabled:opacity-40"
            >
              Send
            </button>
          </form>
        </footer>
      )}
    </div>
  );
}
