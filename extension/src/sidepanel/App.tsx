import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import type { ScrapedRO } from '../shared/types';
import type { Car, ChatMsg } from './types';
import { useChat, useRepairOrder } from './hooks';
import { API, range } from './api';

const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };
const CARD = 'rounded-xl border border-gray-200 bg-white p-3 shadow-sm';

// ── header: car switcher + tabs ───────────────────────────────────────────────
function Header({ ro, cars, onSwitch, tab, onTab }: {
  ro: ScrapedRO | null; cars: Car[]; onSwitch: (id: number) => void;
  tab: 'vehicle' | 'assistant'; onTab: (t: 'vehicle' | 'assistant') => void;
}) {
  return (
    <header className="border-b border-gray-200 px-3 pt-3">
      <select
        value={ro?.id ?? ''}
        onChange={(e) => onSwitch(Number(e.target.value))}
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
            onClick={() => onTab(t)}
            className={`flex-1 rounded-t-md px-3 py-1.5 text-[13px] font-medium ${
              tab === t ? 'border-b-2 border-blue-600 text-blue-700' : 'text-gray-500 hover:text-gray-700'
            }`}
          >
            {t === 'assistant' ? 'Assistant' : 'Vehicle'}
          </button>
        ))}
      </div>
    </header>
  );
}

// ── vehicle tab: RO summary + inspection ──────────────────────────────────────
function VehiclePanel({ ro }: { ro: ScrapedRO }) {
  return (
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
  );
}

// ── message cards ─────────────────────────────────────────────────────────────
type SoundMsg = Extract<ChatMsg, { kind: 'sound' }>;
type DiagnosisMsg = Extract<ChatMsg, { kind: 'diagnosis' }>;
type QuestionMsg = Extract<ChatMsg, { kind: 'question' }>;
type RecommendationMsg = Extract<ChatMsg, { kind: 'recommendation' }>;

function UserBubble({ text }: { text: string }) {
  return <div className="ml-auto max-w-[85%] rounded-2xl bg-blue-600 px-3 py-1.5 text-white">{text}</div>;
}

function SoundCard({ msg, active, onAnalyze, onUpload }: {
  msg: SoundMsg; active: boolean; onAnalyze: () => void; onUpload: (e: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <div className={CARD}>
      <p className="mb-2 font-medium">Let’s start with the sound.</p>
      {msg.clip && (
        <div className="mb-2">
          <div className="mb-1 text-[12px] text-gray-500">{msg.clip.label}</div>
          <audio controls src={chrome.runtime.getURL(msg.clip.file)} className="w-full" />
        </div>
      )}
      <div className="flex flex-col gap-2">
        {msg.clip && (
          <button
            onClick={onAnalyze}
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
          {msg.clip ? 'or upload your own recording' : 'Upload a recording'}
          <input type="file" accept="audio/*,.wav" className="hidden" disabled={!active} onChange={onUpload} />
        </label>
      </div>
    </div>
  );
}

function DiagnosisCard({ msg }: { msg: DiagnosisMsg }) {
  return (
    <div className={CARD}>
      <p className="mb-2">
        <span className="font-semibold">{msg.verdict}</span>
        <span className="text-gray-500"> · fault {Math.round(msg.faultP * 100)}%</span>
      </p>
      <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
        {msg.causes.slice(0, 3).map((c, k) => (
          <li key={k} className="flex items-center gap-2">
            <span className="h-1.5 shrink-0 rounded-full bg-blue-500" style={{ width: `${Math.max(8, c.p * 90)}px` }} />
            <span className="font-medium capitalize">{c.part.replace('_', ' ')}</span>
            <span className="text-[12px] text-gray-400">{Math.round(c.p * 100)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function QuestionCard({ msg, active, onPick }: {
  msg: QuestionMsg; active: boolean; onPick: (choiceId: string, label: string) => void;
}) {
  return (
    <div className={CARD}>
      <p className="mb-2 font-medium">{msg.text}</p>
      <div className="flex flex-col gap-1.5">
        {msg.choices.map((c) => (
          <button
            key={c.id}
            onClick={() => onPick(c.id, c.label)}
            disabled={!active || msg.picked !== null}
            className={`rounded-lg border px-3 py-2 text-left transition ${
              msg.picked === c.id
                ? 'border-blue-500 bg-blue-50 font-medium text-blue-800'
                : active && msg.picked === null
                  ? 'border-gray-300 hover:border-blue-400 hover:bg-blue-50/40'
                  : 'border-gray-200 text-gray-400'
            }`}
          >
            {c.label}
          </button>
        ))}
      </div>
    </div>
  );
}

// the real RepairPal estimate with NAPA parts + photos
function RecommendationCard({ msg }: { msg: RecommendationMsg }) {
  const est = msg.estimate;
  return (
    <div className={CARD}>
      <p className="mb-2">{msg.summary}</p>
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
}

function TypingDots() {
  return (
    <div className="flex gap-1 px-1 text-gray-400">
      <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.2s]" />
      <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:-0.1s]" />
      <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400" />
    </div>
  );
}

// ── chat tab: the transcript ──────────────────────────────────────────────────
function ChatPanel({ chat }: { chat: ReturnType<typeof useChat> }) {
  const bottomRef = useRef<HTMLDivElement>(null);
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [chat.messages, chat.busy]);

  return (
    <div className="flex flex-col gap-3">
      {chat.messages.map((m, i) => {
        const active = i === chat.messages.length - 1 && !chat.busy;
        if (m.role === 'user') return <UserBubble key={i} text={m.text} />;
        if (m.kind === 'sound')
          return <SoundCard key={i} msg={m} active={active} onAnalyze={() => chat.analyzeClip(m.clip!)} onUpload={chat.onUpload} />;
        if (m.kind === 'diagnosis') return <DiagnosisCard key={i} msg={m} />;
        if (m.kind === 'question') return <QuestionCard key={i} msg={m} active={active} onPick={chat.pick} />;
        return <RecommendationCard key={i} msg={m} />;
      })}
      {chat.busy && <TypingDots />}
      <div ref={bottomRef} />
    </div>
  );
}

// ── composer: free-text input ─────────────────────────────────────────────────
function Composer({ chat }: { chat: ReturnType<typeof useChat> }) {
  const disabled = chat.sessionId == null || chat.busy;
  return (
    <footer className="border-t border-gray-200 p-2">
      <form onSubmit={(e) => { e.preventDefault(); chat.send(); }} className="flex items-center gap-2">
        <input
          value={chat.draft}
          onChange={(e) => chat.setDraft(e.target.value)}
          disabled={disabled}
          placeholder={chat.sessionId == null ? 'Analyze a sound to begin…' : 'Type a message…'}
          className="flex-1 rounded-full border border-gray-300 px-3 py-1.5 text-[13px] outline-none focus:border-blue-400 disabled:bg-gray-50 disabled:text-gray-400"
        />
        <button
          type="submit"
          disabled={disabled || !chat.draft.trim()}
          className="rounded-full bg-blue-600 px-3.5 py-1.5 font-medium text-white transition hover:bg-blue-700 disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </footer>
  );
}

export function App() {
  const { ro, error, cars, goTo } = useRepairOrder();
  const chat = useChat(ro);
  const [tab, setTab] = useState<'vehicle' | 'assistant'>('assistant');

  return (
    <div className="flex h-full flex-col text-[13px] text-gray-800" style={{ fontFamily: 'system-ui' }}>
      <Header ro={ro} cars={cars} onSwitch={goTo} tab={tab} onTab={setTab} />

      <main className="flex-1 overflow-y-auto px-3 py-3">
        {!ro ? (
          <p className="text-gray-500">
            {error ?? 'Reading the page…'}
            {cars.length > 0 ? ' Pick a car above to open it.' : ''}
          </p>
        ) : tab === 'vehicle' ? (
          <VehiclePanel ro={ro} />
        ) : (
          <ChatPanel chat={chat} />
        )}
      </main>

      {tab === 'assistant' && ro && <Composer chat={chat} />}
    </div>
  );
}
