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

// Tell the side panel which RO is on screen, but only when it actually changed.
// We can't patch the page's history.pushState — content scripts run in an isolated
// JS world and wouldn't see the page's calls — so instead we watch the rendered DOM.
// "The displayed car changed" is exactly "the new car is now safe to scrape", which
// covers every navigation: full load, in-page nav button (pushState), and back/forward.
let lastId = 0;
function broadcastIfChanged() {
  const ro = scrape();
  if (!ro || !ro.id || ro.id === lastId) return;
  lastId = ro.id;
  chrome.runtime.sendMessage({ type: 'RO_CHANGED', ro }).catch(() => {}); // rejects when no panel is open — expected
}

// Debounce the observer: a single render fires many mutations; coalesce them, then
// scrape once the dust settles.
let timer: ReturnType<typeof setTimeout> | undefined;
const observer = new MutationObserver(() => {
  clearTimeout(timer);
  timer = setTimeout(broadcastIfChanged, 120);
});
observer.observe(document.documentElement, { childList: true, subtree: true, characterData: true });

// in case the page is already rendered when we inject
broadcastIfChanged();

// keep answering the panel's one-shot pull on open
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === "GET_RO") {
    sendResponse(scrape());
  }
  return true;
})
