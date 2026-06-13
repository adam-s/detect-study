import { useEffect, useState } from 'react';
import type { ScrapedRO } from '../shared/types';

type Cause = { part: string; p: number; note: string };
type Diagnosis = {
  verdict: string;
  fault_probability: number;
  engine_knock_probability: number;
  top_causes: Cause[];
};

const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };

export function App() {
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [diag, setDiag] = useState<Diagnosis | null>(null);
  const [busy, setBusy] = useState(false);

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

  async function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setDiag(null);
    const form = new FormData();
    form.append('file', file);
    form.append('repair_order_id', '1'); // the Civic; real RO→id mapping comes later
    const res = await fetch('http://localhost:8000/sound/upload', { method: 'POST', body: form });
    setDiag(await res.json());
    setBusy(false);
  }

  if (error) return <p style={{ padding: 16 }}>{error}</p>;
  if (!ro) return <p style={{ padding: 16 }}>Reading the page…</p>;

  return (
    <div style={{ fontFamily: 'system-ui', padding: 16 }}>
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

      <h3>Sound diagnosis</h3>
      <input type="file" accept="audio/*,.wav" onChange={onPick} />
      {busy && <p>Analyzing…</p>}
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
    </div>
  );
}