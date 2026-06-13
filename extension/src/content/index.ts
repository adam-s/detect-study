import type { ScrapedRO } from '../shared/types';

function scrape(): ScrapedRO | null {
  const root = document.getElementById('ro');
  if (!root) return null;

  const text = (sel: string, el: Element = root) => el.querySelector(sel)?.textContent?.trim() ?? '';

  const items = [...root.querySelectorAll('.item')].map((li) => ({
    group: text('[data-field="group"]', li),
    name: text('[data-field="name"]', li),
    note: text('[data-field="note"]', li),
    severity: (li.getAttribute('data-severity') ?? 'green') as ScrapedRO['items'][number]['severity'],
  }))

  return {
    id: Number(text('[data-field="ro-id"]')),
    roNumber: text('[data-field="ro-number"]'),
    concern: text('#concern').replace(/["""]/g, ''),
    vehicle: {
      year: Number(text('[data-field="year"]')),
      make: text('[data-field="make"]'),
      model: text('[data-field="model"]'),
      vin: text('[data-field="vin"]'),
      mileage: Number(text('[data-field="mileage"]')),
    },
    items,
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === "GET_RO") {
    sendResponse(scrape());
  }
  return true;
})