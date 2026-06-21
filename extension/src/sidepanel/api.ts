// Transport: every call to the backend and the page lives here, framed as plain
// promises so the React hooks stay free of fetch/SSE/chrome.tabs plumbing.
import type { ScrapedRO } from '../shared/types';
import type { Car, ChatMsg } from './types';

export const API = 'http://localhost:8000';
const SITE = 'http://localhost:5173';

// money formatting for estimates
export const money = (n: number) => '$' + Math.round(n).toLocaleString();
export const range = (lo: number, hi: number) => (lo === hi ? money(lo) : `${money(lo)}–${money(hi)}`);

// ── backend ─────────────────────────────────────────────────────────────────
export const fetchCars = () => fetch(`${API}/repair-orders`).then((r) => r.json() as Promise<Car[]>);

export const uploadSound = (file: File, repairOrderId: number, signal: AbortSignal) => {
  const form = new FormData();
  form.append('file', file);
  form.append('repair_order_id', String(repairOrderId));
  return fetch(`${API}/sound/upload`, { method: 'POST', body: form, signal }).then((r) => r.json());
};

export const createSession = (repairOrderId: number, signal: AbortSignal): Promise<number> =>
  fetch(`${API}/chat/sessions`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ repair_order_id: repairOrderId }), signal,
  }).then((r) => r.json()).then((d) => d.session_id);

export const cancelSession = (sessionId: number) =>
  fetch(`${API}/chat/${sessionId}/cancel`, { method: 'POST' }).catch(() => {});

// Stream one agent turn (SSE). Tokens accumulate into the card text; the stream
// ends with a `choices` or `recommendation` frame that becomes the finished card
// (or null if it produced neither). Aborting rejects with an AbortError.
export async function streamTurn(sessionId: number, answer: string | null, signal: AbortSignal): Promise<ChatMsg | null> {
  const res = await fetch(`${API}/chat/${sessionId}/turn`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answer }), signal,
  });
  const reader = res.body!.getReader();
  const dec = new TextDecoder();
  let buf = '', text = '', card: ChatMsg | null = null;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    const frames = buf.split('\n\n');
    buf = frames.pop() ?? '';
    for (const f of frames) {
      if (!f.startsWith('data: ')) continue;
      const a = JSON.parse(f.slice(6));
      if (a.type === 'token') text += a.text;
      else if (a.type === 'choices') card = { role: 'assistant', kind: 'question', text: text.trim(), choices: a.choices, picked: null };
      else if (a.type === 'recommendation') card = { role: 'assistant', kind: 'recommendation', summary: text.trim(), estimate: a.estimate ?? null };
    }
  }
  return card;
}

// ── page bridge (the content script on the fake site) ───────────────────────
// We only ever touch a tab that's already on the fake shop site — never the
// arbitrary active tab. Grabbing whatever is focused and navigating it would
// clobber an unrelated page the user cares about (a video call, their email).
const SITE_GLOB = `${SITE}/*`;

// Bring an existing site tab to the front and return its id. Returns undefined
// when no tab is on the site yet (so the caller can show guidance / open one).
export const focusSiteTab = async (): Promise<number | undefined> => {
  const [tab] = await chrome.tabs.query({ url: SITE_GLOB });
  if (!tab?.id) return undefined;
  await chrome.tabs.update(tab.id, { active: true });
  if (tab.windowId != null) await chrome.windows.update(tab.windowId, { focused: true });
  return tab.id;
};

export const scrapeTab = (tabId: number) =>
  chrome.tabs.sendMessage(tabId, { type: 'GET_RO' }) as Promise<ScrapedRO | null>;

// Drive a car onto the site: reuse the first site tab (focusing it) or open a
// fresh one. Returns the id of the tab that ends up showing the car.
export const navigateToRo = async (roId: number): Promise<number> => {
  const url = `${SITE}/?ro=${roId}`;
  const [tab] = await chrome.tabs.query({ url: SITE_GLOB });
  if (tab?.id) {
    await chrome.tabs.update(tab.id, { url, active: true });
    if (tab.windowId != null) await chrome.windows.update(tab.windowId, { focused: true });
    return tab.id;
  }
  return (await chrome.tabs.create({ url })).id!;
};
