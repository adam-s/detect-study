import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import type { ScrapedRO } from '../shared/types';
import { clipsFor, type ClipMeta } from '../shared/clips';
import type { Car, ChatMsg } from './types';
import {
  cancelSession, createSession, fetchCars, focusSiteTab,
  navigateToRo, scrapeTab, streamTurn, uploadSound,
} from './api';

// Owns the current repair order: reads it from the page when the panel opens,
// follows the page when the user navigates the fake site, and exposes the car
// list plus a programmatic jump for the dropdown.
export function useRepairOrder() {
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cars, setCars] = useState<Car[]>([]);

  // read the RO from an existing site tab on open (never the arbitrary active tab)
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const tabId = await focusSiteTab();
      if (!tabId) return setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      try {
        const scraped = await scrapeTab(tabId);
        if (!cancelled) scraped ? setRo(scraped) : setError('No repair order on this page.');
      } catch {
        if (!cancelled) setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      }
    })();
    return () => { cancelled = true; };
  }, []);

  // the car list for the switcher
  useEffect(() => { fetchCars().then(setCars).catch(() => {}); }, []);

  // Follow the page: the content script broadcasts RO_CHANGED on every navigation
  // (address bar, in-page nav button, back/forward). Adopt the newly shown car.
  // Re-registering on each car keeps the closure fresh — no ref juggling needed.
  const roId = ro?.id;
  useEffect(() => {
    const onMsg = (msg: { type?: string; ro?: ScrapedRO }) => {
      if (msg?.type !== 'RO_CHANGED' || !msg.ro || msg.ro.id === roId) return;
      setError(null);
      setRo(msg.ro);
    };
    chrome.runtime.onMessage.addListener(onMsg);
    return () => chrome.runtime.onMessage.removeListener(onMsg);
  }, [roId]);

  // jump to a car from the dropdown: drive a site tab (reusing or opening one),
  // then wait for it to render
  async function goTo(targetId: number) {
    const tabId = await navigateToRo(targetId);
    const started = Date.now();
    const poll = async () => {
      try {
        const scraped = await scrapeTab(tabId);
        if (scraped && scraped.id === targetId) { setError(null); setRo(scraped); return; }
      } catch { /* content script not re-injected yet */ }
      if (Date.now() - started < 3000) setTimeout(poll, 200);
    };
    setTimeout(poll, 300);
  }

  return { ro, error, cars, goTo };
}

// Owns the assistant conversation for the current car. It restarts itself whenever
// the car changes, so callers never wire up a manual reset.
export function useChat(ro: ScrapedRO | null) {
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState('');
  const abortRef = useRef<AbortController | null>(null);
  const sessionIdRef = useRef<number | null>(null);
  sessionIdRef.current = sessionId;

  // begin a request, cancelling any in-flight one
  function newAbort(): AbortSignal {
    abortRef.current?.abort();
    abortRef.current = new AbortController();
    return abortRef.current.signal;
  }

  // (Re)start on every car change: stop the in-flight turn + old server session,
  // then seed the transcript with the sound step for this car. Keyed on ro.id, so
  // it also covers the first load (null → a car) and a navigation (car → car).
  useEffect(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    if (sessionIdRef.current != null) cancelSession(sessionIdRef.current);
    setSessionId(null);
    setBusy(false);
    setDraft('');
    setMessages(ro ? [{ role: 'assistant', kind: 'sound', clip: clipsFor(ro.roNumber)[0] ?? null }] : []);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- ro.roNumber is derived from ro.id
  }, [ro?.id]);

  async function runTurn(sid: number, answer: string | null, signal: AbortSignal) {
    setBusy(true);
    try {
      const card = await streamTurn(sid, answer, signal);
      if (card) setMessages((m) => [...m, card]);
    } catch (e) {
      if ((e as Error)?.name !== 'AbortError') console.error('chat turn failed', e); // aborted on switch → ignore
    } finally {
      setBusy(false);
    }
  }

  // upload a sound (bundled clip OR the user's file) → diagnosis card → open session
  async function analyze(file: File, label: string) {
    if (!ro || busy) return;
    const signal = newAbort();
    setBusy(true);
    setMessages((m) => [...m, { role: 'user', text: label }]);
    try {
      const d = await uploadSound(file, ro.id, signal);
      setMessages((m) => [...m, { role: 'assistant', kind: 'diagnosis', verdict: d.verdict, faultP: d.fault_probability, causes: d.top_causes }]);
      const sid = await createSession(ro.id, signal);
      setSessionId(sid);
      await runTurn(sid, null, signal);
    } catch {
      setBusy(false); // aborted or failed before runTurn settled
    }
  }

  async function analyzeClip(clip: ClipMeta) {
    const blob = await fetch(chrome.runtime.getURL(clip.file)).then((r) => r.blob());
    analyze(new File([blob], clip.file.split('/').pop()!, { type: 'audio/wav' }), `▶ ${clip.label}`);
  }

  function onUpload(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) analyze(f, `⬆ ${f.name}`);
  }

  function pick(choiceId: string, label: string) {
    if (sessionId == null || busy) return;
    setMessages((m) => [
      ...m.map((msg) => (msg.role === 'assistant' && msg.kind === 'question' && msg.picked === null ? { ...msg, picked: choiceId } : msg)),
      { role: 'user', text: label },
    ]);
    runTurn(sessionId, choiceId, newAbort());
  }

  function send() {
    const t = draft.trim();
    if (!t || sessionId == null || busy) return;
    setDraft('');
    setMessages((m) => [...m, { role: 'user', text: t }]);
    runTurn(sessionId, t, newAbort());
  }

  return { messages, sessionId, busy, draft, setDraft, analyzeClip, onUpload, pick, send };
}
