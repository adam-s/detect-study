#!/usr/bin/env node
/**
 * Red-team visual snapshots of the Detect Study side panel at a THIN (360px) viewport.
 *
 * Loads the built extension and, per SCENARIO, stubs chrome.tabs + fetch so the panel
 * renders that path with mock data — then drives the UI (analyze / answer / upload / type)
 * and screenshots each state to .snapshots/<label>/<scenario>-<state>.png (gitignored).
 *
 * Covers: each car, the no-estimate edge case, a no-clip car, the no-RO error state,
 * the upload widget, and the free-text composer.
 *
 * Also runs a live navigation e2e (when the fake site is up): drives the REAL content
 * script — an in-page nav button (pushState) and an address-bar reload — and asserts
 * the panel's car selector follows. Skipped if :5173 is down.
 *
 *   cd extension && node scripts/snapshot.mjs [--label=round1] [--headed]
 *
 * Part photos load from the live backend (:8000/parts/*), so start it first (scripts/dev.sh).
 * Requires a prior `pnpm --filter extension build`.
 */
import { chromium } from '@playwright/test';
import { mkdtempSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const EXT = resolve(__dirname, '..');
const DIST = resolve(EXT, 'dist');

const args = Object.fromEntries(
  process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => {
    const [k, v] = a.replace(/^--/, '').split('=');
    return [k, v ?? 'true'];
  }),
);
const LABEL = args.label ?? 'latest';
const OUT = resolve(EXT, '.snapshots', LABEL);
mkdirSync(OUT, { recursive: true });
const HEADLESS = !args.headed;
const WIDTH = Number(args.width ?? 360);
const SITE_URL = 'http://localhost:5173';

// Runs in the page BEFORE the app boots: fake the scrape + the backend for ONE scenario `s`.
const STUB = (s) => {
  try {
    if (window.chrome && chrome.tabs) {
      chrome.tabs.query = async () => [{ id: 1 }];
      chrome.tabs.sendMessage = async (_id, msg) => (msg && msg.type === 'GET_RO' ? s.ro : null);
      chrome.tabs.update = async () => {};
    }
  } catch {}
  const json = (o) => new Response(JSON.stringify(o), { headers: { 'Content-Type': 'application/json' } });
  const sse = (frames) => {
    const enc = new TextEncoder();
    return new Response(
      new ReadableStream({ start(c) { for (const f of frames) c.enqueue(enc.encode('data: ' + JSON.stringify(f) + '\n\n')); c.close(); } }),
      { headers: { 'Content-Type': 'text/event-stream' } },
    );
  };
  const toks = (t) => t.split(' ').map((w) => ({ type: 'token', text: w + ' ' }));
  let turn = 0;
  const orig = window.fetch.bind(window);
  window.fetch = async (u, o) => {
    u = String(u);
    if (u.endsWith('/repair-orders')) return json(s.cars);
    if (u.endsWith('/chat/sessions')) return json({ session_id: 1 });
    if (u.includes('/chat/') && u.endsWith('/cancel')) return json({ ok: true });
    if (u.includes('/chat/') && u.endsWith('/turn')) {
      const t = s.turns[Math.min(turn, s.turns.length - 1)];
      turn += 1;
      return sse([...toks(t.text), t.frame, { type: 'done' }]);
    }
    if (u.endsWith('/sound/upload')) return json(s.diagnosis);
    return orig(u, o); // /parts/* images fall through to the live backend
  };
};

// ── fixtures ────────────────────────────────────────────────────────────────
const Q = (text, choices) => ({ text, frame: { type: 'choices', choices } });
const REC = (text, estimate) => ({ text, frame: { type: 'recommendation', estimate } });
const ch = (...labels) => labels.map((l, i) => ({ id: String.fromCharCode(97 + i), label: l }));

const CARS = [
  { id: 1, ro_number: 'RO-1001', vehicle: { year: 2016, make: 'Honda', model: 'Civic' } },
  { id: 2, ro_number: 'RO-1002', vehicle: { year: 2014, make: 'Ford', model: 'F-150' } },
  { id: 3, ro_number: 'RO-1003', vehicle: { year: 2018, make: 'Toyota', model: 'Camry' } },
  { id: 4, ro_number: 'RO-1004', vehicle: { year: 2015, make: 'Subaru', model: 'Outback' } },
  { id: 5, ro_number: 'RO-1005', vehicle: { year: 2017, make: 'VW', model: 'Jetta' } },
];
const ro = (id, roNumber, year, make, model, concern, items) => ({
  id, roNumber, concern, vehicle: { year, make, model, vin: 'VIN' + id, mileage: 98000 }, items,
});
const DIAG = (causes) => ({ verdict: 'likely fault', fault_probability: 0.94, engine_knock_probability: 0.3, top_causes: causes });
const BRAKE_DIAG = DIAG([{ part: 'brakes', p: 0.86, note: '' }, { part: 'belt', p: 0.05, note: '' }, { part: 'low_oil', p: 0.04, note: '' }]);

const CIVIC_ESTIMATE = {
  operation: 'Brake Pad and Rotor Replacement', labor_low: 443, labor_high: 650, total_low: 1203, total_high: 1489,
  parts: [
    { part: 'Disc Brake Anti-Rattle Clip', position: 'Front Upper', quantity: 2, price_low: 32, price_high: 32, image: 'disc-brake-anti-rattle-clip.jpg', napa_title: 'NAPA Disc Brake Hardware Kit', pid: 'UBK82309K' },
    { part: 'Disc Brake Anti-Rattle Clip', position: 'Front Lower', quantity: 2, price_low: 27, price_high: 27, image: 'disc-brake-anti-rattle-clip.jpg', napa_title: 'NAPA Disc Brake Hardware Kit', pid: 'UBK82309K' },
    { part: 'Disc Brake Pad Set', position: 'Front', quantity: 1, price_low: 93, price_high: 93, image: 'disc-brake-pad-set.jpg', napa_title: 'NAPA Proformer Disc Brake Pads Ceramic', pid: 'PFZPF8330X' },
    { part: 'Disc Brake Pad Set', position: 'Rear', quantity: 1, price_low: 93, price_high: 93, image: 'disc-brake-pad-set.jpg', napa_title: 'NAPA Proformer Disc Brake Pads Ceramic', pid: 'PFZPF8330X' },
    { part: 'Disc Brake Rotor', position: 'Front', quantity: 2, price_low: 257, price_high: 297, image: 'disc-brake-rotor.jpg', napa_title: 'Brembo Brake Rotor, Solid Gray Cast Iron', pid: 'BQR08908411' },
    { part: 'Disc Brake Rotor', position: 'Rear', quantity: 2, price_low: 257, price_high: 297, image: 'disc-brake-rotor.jpg', napa_title: 'Brembo Brake Rotor, Solid Gray Cast Iron', pid: 'BQR08908411' },
  ],
};

const civicItems = [
  { group: 'Brakes', name: 'Front brake pads', note: '2mm remaining', severity: 'red' },
  { group: 'Brakes', name: 'Rotors', note: 'light scoring', severity: 'yellow' },
];

const SCENARIOS = [
  {
    name: 'civic-full',
    data: { ro: ro(1, 'RO-1001', 2016, 'Honda', 'Civic', 'grinding when braking', civicItems), cars: CARS, diagnosis: BRAKE_DIAG,
      turns: [Q('When does the noise happen?', ch('Only while braking', 'On cold start, then fades', 'Constantly with RPM')),
              Q('What do you observe at the wheel?', ch('Pulsing in the pedal', 'Shimmy in the steering', 'Steady, no change')),
              REC('Based on the complaint and inspection, here’s the estimate for Brake Pad and Rotor Replacement:', CIVIC_ESTIMATE)] },
    async drive(page, shot) {
      await shot('01-sound');
      await page.getByRole('button', { name: 'Analyze this sound' }).click(); await page.waitForTimeout(800);
      await shot('02-question');
      await page.getByRole('button', { name: 'Only while braking' }).click(); await page.waitForTimeout(800);
      await page.getByRole('button', { name: 'Pulsing in the pedal' }).click(); await page.waitForTimeout(900);
      await shot('03-recommendation');
    },
  },
  {
    name: 'camry-no-estimate',
    data: { ro: ro(3, 'RO-1003', 2018, 'Toyota', 'Camry', 'knocking under accel', []), cars: CARS, diagnosis: DIAG([{ part: 'low_oil', p: 0.7, note: '' }, { part: 'brakes', p: 0.1, note: '' }]),
      turns: [Q('When does the knock occur?', ch('Under acceleration', 'At idle', 'On startup')),
              Q('Oil level?', ch('Low', 'Normal', 'Unknown')),
              REC('No itemized estimate is on file for this repair.', null)] },
    async drive(page, shot) {
      await page.getByRole('button', { name: 'Analyze this sound' }).click(); await page.waitForTimeout(800);
      await page.getByRole('button', { name: 'Under acceleration' }).click(); await page.waitForTimeout(800);
      await page.getByRole('button', { name: 'Low' }).click(); await page.waitForTimeout(800);
      await shot('recommendation-none'); // edge case: graceful "no estimate" card
    },
  },
  {
    name: 'no-clip',
    data: { ro: ro(9, 'RO-9999', 2020, 'Tesla', 'Model 3', 'whir when turning', []), cars: CARS, diagnosis: BRAKE_DIAG, turns: [] },
    async drive(page, shot) { await shot('sound-upload-only'); }, // no bundled clip → upload-only widget
  },
  {
    name: 'error-no-ro',
    data: { ro: null, cars: CARS, diagnosis: BRAKE_DIAG, turns: [] },
    async drive(page, shot) { await shot('error'); },
  },
  {
    name: 'upload-widget',
    data: { ro: ro(1, 'RO-1001', 2016, 'Honda', 'Civic', 'grinding when braking', civicItems), cars: CARS, diagnosis: BRAKE_DIAG,
      turns: [Q('From your recording, when is the noise worst?', ch('Braking', 'Cold start', 'Always')), Q('Anything else?', ch('Yes', 'No')), REC('Estimate:', CIVIC_ESTIMATE)] },
    async drive(page, shot) {
      await page.setInputFiles('input[type=file]', { name: 'my-recording.wav', mimeType: 'audio/wav', buffer: Buffer.from('RIFFfakeaudio') });
      await page.waitForTimeout(900);
      await shot('after-upload'); // user "⬆ my-recording.wav" → diagnosis → question
    },
  },
  {
    name: 'composer',
    data: { ro: ro(1, 'RO-1001', 2016, 'Honda', 'Civic', 'grinding when braking', civicItems), cars: CARS, diagnosis: BRAKE_DIAG,
      turns: [Q('What do you observe?', ch('Pulsing', 'Shimmy', 'Steady')), Q('And the rotors?', ch('Scored', 'Smooth')), REC('Estimate:', CIVIC_ESTIMATE)] },
    async drive(page, shot) {
      await page.getByRole('button', { name: 'Analyze this sound' }).click(); await page.waitForTimeout(800); // → Q1, composer enabled
      await page.fill('input[placeholder*="Type a message"]', 'the rotors look deeply scored and pads are paper-thin');
      await shot('composer-typed');
      await page.getByRole('button', { name: 'Send' }).click(); await page.waitForTimeout(800);
      await shot('composer-sent'); // free-text user bubble → next turn
    },
  },
];

// ── live navigation e2e ───────────────────────────────────────────────────
// The content script must broadcast RO_CHANGED whenever the rendered car changes,
// and the panel must adopt it. We drive the real fake site two ways and assert the
// panel's <select> follows. Returns a problem count (0 = clean), 0 if site is down.
async function siteUp() {
  try { return (await fetch(SITE_URL, { signal: AbortSignal.timeout(2500) })).ok; }
  catch { return false; }
}

async function navCheck(ctx, extId) {
  if (!(await siteUp())) {
    console.log(`  ! navigation: ${SITE_URL} down — skipped (start it with scripts/dev.sh)`);
    return 0;
  }
  console.log('\nnavigation e2e (live content script)');
  const site = await ctx.newPage();
  await site.goto(`${SITE_URL}/?ro=1`);
  await site.waitForSelector('[data-field="ro-id"]', { state: 'attached' });

  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: WIDTH, height: 820 });
  const errors = [];
  panel.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  panel.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.waitForTimeout(800);

  let problems = 0;
  // helper: assert the panel selector reached `id` after some navigation
  const expect = async (label, id, file) => {
    const v = await panel.locator('select').inputValue();
    await panel.screenshot({ path: resolve(OUT, file), fullPage: true });
    if (v === String(id)) { process.stdout.write(`  ✓ ${label} → panel selector = ${id}\n`); }
    else { console.log(`  ✗ ${label} → panel selector = "${v}", expected "${id}"`); problems += 1; }
  };

  // 1) in-page nav button (pushState, no reload) → Subaru (id 4)
  await site.getByRole('button', { name: /Subaru Outback/ }).click();
  await site.waitForTimeout(1500); // refetch + re-render + observer debounce + message hop
  await expect('in-page nav (pushState)', 4, 'navigation-after-inpage.png');

  // 2) address-bar / full reload → Camry (id 3); content script re-injects fresh
  await site.goto(`${SITE_URL}/?ro=3`);
  await site.waitForSelector('[data-field="ro-id"]', { state: 'attached' });
  await panel.waitForTimeout(1500);
  await expect('address-bar reload', 3, 'navigation-after-reload.png');

  if (errors.length) { console.log(`  ✗ navigation: console errors:\n      ${errors.join('\n      ')}`); problems += 1; }
  await site.close();
  await panel.close();
  return problems;
}

async function main() {
  console.log(`\nDetect Study red-team snapshot  ·  ${WIDTH}px  ·  ${OUT}\n`);
  const userDataDir = mkdtempSync(resolve(tmpdir(), 'detect-snap-'));
  const ctx = await chromium.launchPersistentContext(userDataDir, {
    channel: 'chromium', headless: HEADLESS,
    args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`],
  });
  let [sw] = ctx.serviceWorkers();
  if (!sw) sw = await ctx.waitForEvent('serviceworker', { timeout: 10_000 });
  const extId = sw.url().split('/')[2];

  let problems = 0;
  for (const s of SCENARIOS) {
    const page = await ctx.newPage();
    await page.setViewportSize({ width: WIDTH, height: 820 });
    await page.addInitScript(STUB, s.data);
    const errors = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
    await page.goto(`chrome-extension://${extId}/sidepanel.html`);
    await page.waitForTimeout(600);

    const shot = async (state) => {
      await page.screenshot({ path: resolve(OUT, `${s.name}-${state}.png`), fullPage: true });
      process.stdout.write(`  ✓ ${s.name}-${state}\n`);
    };
    try {
      await s.drive(page, shot);
    } catch (e) {
      console.log(`  ✗ ${s.name}: drive failed — ${e.message}`);
      problems += 1;
    }
    if (errors.length) {
      console.log(`  ✗ ${s.name}: console errors:\n      ${errors.join('\n      ')}`);
      problems += 1;
    }
    await page.close();
  }

  problems += await navCheck(ctx, extId);

  await ctx.close();
  console.log(problems ? `\n✗ ${problems} scenario(s) had problems\n` : `\n✓ all scenarios clean (no console errors)\n`);
  console.log('output:', OUT, '\n');
  process.exit(problems ? 1 : 0);
}

main().catch((err) => { console.error('snapshot failed:', err); process.exit(1); });
