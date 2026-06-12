import { useEffect, useState } from 'react';

type Item = { group: string; name: string; severity: string; note: string };
type RO = {
  ro_number: string;
  customer_concern: string;
  odometer: number;
  vehicle: { vin: string; year: number; make: string; model: string; mileage: number };
  inspection: { items: Item[] };
};

export function App() {
  const [ro, setRo] = useState<RO | null>(null);
  useEffect(() => {
    let cancelled = false;
    fetch('http://localhost:8000/repair-orders/1')
      .then((r) => r.json())
      .then((data: RO) => {
        if (!cancelled) setRo(data);
      });
    return () => {
      cancelled = true;
    }
  }, []);

  if (!ro) return <p>Loading..</p>;

  const v = ro.vehicle;



  return (
    <main id="ro" style={{ fontFamily: 'system-ui', padding: 24 }}>
      <h1>
        Repair Order <span data-field="ro-number">{ro.ro_number}</span>
      </h1>
      <section id="vehicle">
        <span data-field="year">{v.year}</span> <span data-field="make">{v.make}</span>{' '}
        <span data-field="model">{v.model}</span> · VIN <span data-field="vin">{v.vin}</span> ·{' '}
        <span data-field="mileage">{v.mileage}</span> mi
      </section>
      <p id="concern">“{ro.customer_concern}”</p>
      <h2>Inspection</h2>
      <ul id="inspection">
        {ro.inspection.items.map((it, i) => (
          <li key={i} className="item" data-severity={it.severity}>
            <span data-field="group">{it.group}</span> —{' '}
            <span data-field="name">{it.name}</span>: <span data-field="note">{it.note}</span>
          </li>
        ))}
      </ul>
    </main>
  );
}