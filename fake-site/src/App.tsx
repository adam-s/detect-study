import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';

const API = 'http://localhost:8000';
const get = (path: string) => fetch(API + path).then((r) => r.json());

type Summary = { id: number; ro_number: string; vehicle: { year: number; make: string; model: string } };

export function App() {
  // initial car comes from the URL (?ro=2) so the extension can deep-link straight to a car
  const [roId, setRoId] = useState(() => Number(new URLSearchParams(window.location.search).get('ro')) || 1);

  // the list of cars for the switcher — fetched once, cached forever under ['ros']
  const ros = useQuery<Summary[]>({ queryKey: ['ros'], queryFn: () => get('/repair-orders') });

  // the selected RO — the KEY includes roId, so changing roId refetches (and caches per id)
  const ro = useQuery({ queryKey: ['ro', roId], queryFn: () => get(`/repair-orders/${roId}`) });

  // undefined until the RO loads → `enabled` makes these WAIT instead of hitting /vehicles/undefined/…
  const vehicleId = ro.data?.vehicle?.id;
  const maint = useQuery({ queryKey: ['maint', vehicleId], queryFn: () => get(`/vehicles/${vehicleId}/maintenance-state`), enabled: vehicleId != null });
  const recs = useQuery({ queryKey: ['recs', vehicleId], queryFn: () => get(`/vehicles/${vehicleId}/recommendations`), enabled: vehicleId != null });

  // every hook is ABOVE this early return (Rules of Hooks)
  if (ro.isLoading || !ro.data) return <p style={{ padding: 24 }}>Loading…</p>;
  const v = ro.data.vehicle;

    return (
    <main id="ro" style={{ fontFamily: 'system-ui', padding: 24 }}>
      <nav style={{ marginBottom: 16 }}>
        {ros.data?.map((s) => (
          <button key={s.id} data-ro-id={s.id}
                  onClick={() => { setRoId(s.id); window.history.pushState(null, '', `?ro=${s.id}`); }}
                  style={{ marginRight: 8, fontWeight: s.id === roId ? 700 : 400 }}>
            {s.vehicle.year} {s.vehicle.make} {s.vehicle.model}
          </button>
        ))}
      </nav>

      <h1>Repair Order <span data-field="ro-number">{ro.data.ro_number}</span></h1>
      <span data-field="ro-id" hidden>{ro.data.id}</span>   {/* threaded id — Substep 6 */}
      <section id="vehicle">
        <span data-field="year">{v.year}</span> <span data-field="make">{v.make}</span>{' '}
        <span data-field="model">{v.model}</span> · VIN <span data-field="vin">{v.vin}</span> ·{' '}
        <span data-field="mileage">{v.mileage}</span> mi
      </section>
      <p id="concern">“{ro.data.customer_concern}”</p>

      <h2>Inspection</h2>
      <ul id="inspection">
        {ro.data.inspection.items.map((it: any, i: number) => (
          <li key={i} className="item" data-severity={it.severity}>
            <span data-field="group">{it.group}</span> —{' '}
            <span data-field="name">{it.name}</span>: <span data-field="note">{it.note}</span>
          </li>
        ))}
      </ul>

      <h2>What's due</h2>
      <ul>
        {maint.data?.filter((d: any) => d.status !== 'ok').map((d: any, i: number) => (
          <li key={i}>{d.job_category}: <strong>{d.status}</strong>
            {d.miles_over ? ` (${d.miles_over} mi over)` : ''}</li>
        ))}
      </ul>

      <h2>Recommendations</h2>
      <ul>
        {recs.data?.map((r: any, i: number) => (
          <li key={i} style={{ color: r.severity === 'red' ? '#c0392b' : '#b8860b' }}>
            <strong>{r.job}</strong> — {r.reason}
          </li>
        ))}
      </ul>
    </main>
  );
}