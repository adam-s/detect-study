import { useEffect, useReducer, useState } from 'react';
import type { ScrapedRO } from '../shared/types';
import { clipsFor } from '../shared/clips';

type Cause = { part: string; p: number; note: string };
type Diagnosis = {
  verdict: string;
  fault_probability: number;
  engine_knock_probability: number;
  top_causes: Cause[];
};

type Car = { id: number; ro_number: string; vehicle: { year: number; make: string; model: string } };

const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };

// ── the agent DIALOG is a multi-step streaming machine → one reducer ──
type Choice = { id: string; label: string };
type Turn = {
  status: 'idle' | 'streaming' | 'ready';
  text: string;
  choices: Choice[];
  selected: string | null;
};
const initialTurn: Turn = { status: 'idle', text: '', choices: [], selected: null };

function turnReducer(s: Turn, a: any): Turn {
  switch (a.type) {
    case 'ask':     return { status: 'streaming', text: '', choices: [], selected: null };
    case 'token':   return { ...s, text: s.text + a.text };   // reads LIVE s.text — never stale
    case 'choices': return { ...s, choices: a.choices };
    case 'done':    return { ...s, status: 'ready' };
    case 'pick':    return { ...s, selected: a.id };
    case 'reset':   return initialTurn;                        // new car → blank slate
    default:        return s;
  }
}

export function App() {
  // PAGE + DIAGNOSTICS — simple/local state:
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [diag, setDiag] = useState<Diagnosis | null>(null);
  const [busy, setBusy] = useState(false);
  const [cars, setCars] = useState<Car[]>([]);

  // DIALOG — a streaming machine, so a reducer:
  const [turn, dispatch] = useReducer(turnReducer, initialTurn);

  // 1) scrape whatever car the page is currently showing
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) return setError('No active tab.');
      try {
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(tab.id, { type: 'GET_RO' });
        if (!cancelled) scraped ? setRo(scraped) : setError('No repair order on this page.');
      } catch {
        if (!cancelled) setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  // 2) the roster of cars for the switcher buttons (labels only — the *values* still come from the page)
  useEffect(() => {
    fetch('http://localhost:8000/repair-orders')
      .then((r) => r.json())
      .then(setCars)
      .catch(() => {});
  }, []);

  // a switcher button: deep-link the PAGE to that car (?ro=id), then take the panel's values FROM
  // the reloaded page by polling its content script until it reports the requested car.
  async function goTo(roId: number) {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) return;
    const tabId = tab.id;
    setDiag(null);
    dispatch({ type: 'reset' });
    await chrome.tabs.update(tabId, { url: `http://localhost:5173/?ro=${roId}` });
    const started = Date.now();
    const poll = async () => {
      try {
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(tabId, { type: 'GET_RO' });
        if (scraped && scraped.id === roId) { setError(null); setRo(scraped); return; } // page reloaded & ready
      } catch {
        /* content script not re-injected yet after the reload — keep waiting */
      }
      if (Date.now() - started < 3000) setTimeout(poll, 200);
    };
    setTimeout(poll, 300); // give the navigation a head start
  }

  // attach a bundled clip → push it through the SAME /sound/upload form the file input used
  async function attachClip(clip: { file: string }, repairOrderId: number) {
    setBusy(true);
    setDiag(null);
    const blob = await fetch(chrome.runtime.getURL(clip.file)).then((r) => r.blob());
    const form = new FormData();
    form.append('file', new File([blob], clip.file.split('/').pop()!, { type: 'audio/wav' }));
    form.append('repair_order_id', String(repairOrderId));
    const res = await fetch('http://localhost:8000/sound/upload', { method: 'POST', body: form });
    setDiag(await res.json());
    setBusy(false);
  }

  async function askAgent() {
    if (!ro) return;
    dispatch({ type: 'ask' });

    const res = await fetch('http://localhost:8000/chat/turn', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repair_order_id: ro.id }),
    });

    const reader = res.body!.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const frames = buf.split('\n\n');
        buf = frames.pop() ?? '';
        for (const frame of frames) {
          if (!frame.startsWith('data: ')) continue;
          dispatch(JSON.parse(frame.slice(6)));
        }
      }
    } finally {
      dispatch({ type: 'done' });
    }
  }

  return (
    <div style={{ fontFamily: 'system-ui', padding: 16 }}>
      {/* switcher ALWAYS renders — so you can navigate to a car even with no shop page open */}
      <div style={{ marginBottom: 12 }}>
        {cars.map((c) => (
          <button
            key={c.id}
            onClick={() => goTo(c.id)}
            style={{ marginRight: 6, marginBottom: 6, fontWeight: ro?.id === c.id ? 700 : 400 }}
          >
            {c.vehicle.year} {c.vehicle.make} {c.vehicle.model}
          </button>
        ))}
      </div>

      {!ro ? (
        <p style={{ color: '#777', fontSize: 13 }}>
          {error ?? 'Reading the page…'}{cars.length > 0 ? ' Pick a car above to open it.' : ''}
        </p>
      ) : (
        <>
          <h2>{ro.roNumber}</h2>
          <p>
            {ro.vehicle.year} {ro.vehicle.make} {ro.vehicle.model} · {ro.vehicle.mileage.toLocaleString()} mi
          </p>
          <p style={{ fontStyle: 'italic' }}>“{ro.concern}”</p>

          <h3>Inspection</h3>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {ro.items.map((it, i) => (
              <li key={i} style={{ borderLeft: `4px solid ${COLOR[it.severity]}`, padding: '4px 8px', margin: '4px 0' }}>
                <strong>{it.group}</strong> — {it.name} <em>({it.note})</em>
              </li>
            ))}
          </ul>

          <h3>Sound</h3>
          {clipsFor(ro.roNumber).length === 0 && <p style={{ fontSize: 13, color: '#777' }}>No sound on file for this car.</p>}
          {clipsFor(ro.roNumber).map((clip) => (
            <div key={clip.file} style={{ marginBottom: 10 }}>
              <div style={{ fontSize: 13, marginBottom: 4 }}>{clip.label}</div>
              <audio controls src={chrome.runtime.getURL(clip.file)} style={{ width: '100%' }} />
              <button onClick={() => attachClip(clip, ro.id)} disabled={busy} style={{ marginTop: 4 }}>
                {busy ? 'Analyzing…' : 'Attach & analyze'}
              </button>
            </div>
          ))}
          {diag && (
            <div style={{ marginTop: 8 }}>
              <p>
                <strong>{diag.verdict}</strong> (fault p={diag.fault_probability.toFixed(2)})
              </p>
              <ul style={{ listStyle: 'none', padding: 0 }}>
                {diag.top_causes.map((c, i) => (
                  <li key={i}>
                    {Math.round(c.p * 100)}% — <strong>{c.part}</strong> <em>{c.note}</em>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <h3>Ask the assistant</h3>
          <button onClick={askAgent} disabled={turn.status === 'streaming'}>
            {turn.status === 'streaming' ? 'Thinking…' : 'Ask the next question'}
          </button>
          {turn.text && <p style={{ marginTop: 8 }}>{turn.text}</p>}
          {turn.choices.map((c) => (
            <button
              key={c.id}
              onClick={() => dispatch({ type: 'pick', id: c.id })}
              disabled={turn.selected !== null}
              style={{ display: 'block', margin: '4px 0', textAlign: 'left',
                       fontWeight: turn.selected === c.id ? 700 : 400 }}
            >
              {c.label}
            </button>
          ))}
          {turn.selected && <p>You picked <strong>{turn.selected}</strong> — (next turn comes in Phase 5).</p>}
        </>
      )}
    </div>
  );
}
