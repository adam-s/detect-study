#!/usr/bin/env node
/**
 * Visual snapshots of the Detect Study side panel at a THIN (360px) viewport.
 *
 * Loads the built extension, then stubs `chrome.tabs` + `fetch` (via addInitScript)
 * so the panel renders the full flow with mock data — no backend / fake-site needed.
 * Screenshots each chat state to .snapshots/<label>/ (gitignored).
 *
 *   cd extension && node scripts/snapshot.mjs [--label=round1] [--headed]
 *
 * Requires a prior `pnpm --filter extension build` (reads dist/).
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
const WIDTH = Number(args.width ?? 360); // thin side panel

// Runs in the page BEFORE the app boots: fake the scrape + the backend.
const STUB = () => {
  const MOCK_RO = {
    id: 1, roNumber: 'RO-1001', concern: 'grinding when braking',
    vehicle: { year: 2016, make: 'Honda', model: 'Civic', vin: '1HGCV1F30JA000001', mileage: 98000 },
    items: [
      { group: 'Brakes', name: 'Front brake pads', note: '2mm remaining', severity: 'red' },
      { group: 'Brakes', name: 'Rotors', note: 'light scoring', severity: 'yellow' },
    ],
  };
  const CARS = [
    { id: 1, ro_number: 'RO-1001', vehicle: { year: 2016, make: 'Honda', model: 'Civic' } },
    { id: 2, ro_number: 'RO-1002', vehicle: { year: 2014, make: 'Ford', model: 'F-150' } },
    { id: 3, ro_number: 'RO-1003', vehicle: { year: 2018, make: 'Toyota', model: 'Camry' } },
    { id: 4, ro_number: 'RO-1004', vehicle: { year: 2015, make: 'Subaru', model: 'Outback' } },
    { id: 5, ro_number: 'RO-1005', vehicle: { year: 2017, make: 'VW', model: 'Jetta' } },
  ];
  try {
    if (window.chrome && chrome.tabs) {
      chrome.tabs.query = async () => [{ id: 1 }];
      chrome.tabs.sendMessage = async (_id, msg) => (msg && msg.type === 'GET_RO' ? MOCK_RO : null);
      chrome.tabs.update = async () => {};
    }
  } catch {}
  const json = (o) => new Response(JSON.stringify(o), { headers: { 'Content-Type': 'application/json' } });
  const sse = (frames) => {
    const enc = new TextEncoder();
    return new Response(
      new ReadableStream({
        start(c) {
          for (const f of frames) c.enqueue(enc.encode('data: ' + JSON.stringify(f) + '\n\n'));
          c.close();
        },
      }),
      { headers: { 'Content-Type': 'text/event-stream' } },
    );
  };
  const toks = (s) => s.split(' ').map((w) => ({ type: 'token', text: w + ' ' }));
  let turn = 0;
  const orig = window.fetch.bind(window);
  window.fetch = async (u, o) => {
    u = String(u);
    if (u.endsWith('/repair-orders')) return json(CARS);
    if (u.endsWith('/chat/sessions')) return json({ session_id: 1 });
    if (u.includes('/chat/') && u.endsWith('/turn')) {
      turn++;
      if (turn === 1)
        return sse([
          ...toks('When does the noise happen?'),
          { type: 'choices', choices: [
            { id: 'braking', label: 'Only while braking' },
            { id: 'coldstart', label: 'On cold start, then fades' },
            { id: 'rpm', label: 'Constantly, rising with engine RPM' },
          ] },
          { type: 'done' },
        ]);
      if (turn === 2)
        return sse([
          ...toks('Does the feel change while it happens?'),
          { type: 'choices', choices: [
            { id: 'pedal', label: 'A pulse in the brake pedal' },
            { id: 'wheel', label: 'A shimmy in the steering wheel' },
            { id: 'steady', label: 'No — steady and constant' },
          ] },
          { type: 'done' },
        ]);
      return sse([
        ...toks('Based on the complaint and inspection, here’s the estimate for Brake Pad and Rotor Replacement:'),
        { type: 'recommendation', estimate: {
          operation: 'Brake Pad and Rotor Replacement', labor_low: 443, labor_high: 650, total_low: 1203, total_high: 1489,
          parts: [
            { part: 'Disc Brake Anti-Rattle Clip', position: 'Front Upper', quantity: 2, price_low: 32, price_high: 32, image: 'disc-brake-anti-rattle-clip.jpg', napa_title: 'NAPA Disc Brake Hardware Kit', pid: 'UBK82309K' },
            { part: 'Disc Brake Anti-Rattle Clip', position: 'Front Lower', quantity: 2, price_low: 27, price_high: 27, image: 'disc-brake-anti-rattle-clip.jpg', napa_title: 'NAPA Disc Brake Hardware Kit', pid: 'UBK82309K' },
            { part: 'Disc Brake Pad Set', position: 'Front', quantity: 1, price_low: 93, price_high: 93, image: 'disc-brake-pad-set.jpg', napa_title: 'NAPA Proformer Disc Brake Pads Ceramic', pid: 'PFZPF8330X' },
            { part: 'Disc Brake Pad Set', position: 'Rear', quantity: 1, price_low: 93, price_high: 93, image: 'disc-brake-pad-set.jpg', napa_title: 'NAPA Proformer Disc Brake Pads Ceramic', pid: 'PFZPF8330X' },
            { part: 'Disc Brake Rotor', position: 'Front', quantity: 2, price_low: 257, price_high: 297, image: 'disc-brake-rotor.jpg', napa_title: 'Brembo Brake Rotor, Solid Gray Cast Iron', pid: 'BQR08908411' },
            { part: 'Disc Brake Rotor', position: 'Rear', quantity: 2, price_low: 257, price_high: 297, image: 'disc-brake-rotor.jpg', napa_title: 'Brembo Brake Rotor, Solid Gray Cast Iron', pid: 'BQR08908411' },
          ],
        } },
        { type: 'done' },
      ]);
    }
    if (u.endsWith('/sound/upload'))
      return json({ verdict: 'likely fault', fault_probability: 0.96, engine_knock_probability: 0.34,
        top_causes: [{ part: 'brakes', p: 0.86, note: 'worn pads/rotors' }, { part: 'belt', p: 0.05, note: 'serpentine belt' }] });
    return orig(u, o);
  };
};

async function main() {
  console.log(`\nDetect Study snapshot  ·  ${WIDTH}px  ·  ${OUT}\n`);
  const userDataDir = mkdtempSync(resolve(tmpdir(), 'detect-snap-'));
  const ctx = await chromium.launchPersistentContext(userDataDir, {
    channel: 'chromium',
    headless: HEADLESS,
    args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`],
  });

  let [sw] = ctx.serviceWorkers();
  if (!sw) sw = await ctx.waitForEvent('serviceworker', { timeout: 10_000 });
  const extId = sw.url().split('/')[2];

  const page = await ctx.newPage();
  await page.setViewportSize({ width: WIDTH, height: 820 });
  await page.addInitScript(STUB);
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));

  await page.goto(`chrome-extension://${extId}/sidepanel.html`);
  await page.waitForTimeout(700);

  // diagnostics: did the app render anything?
  const rootLen = await page.evaluate(() => document.getElementById('root')?.innerHTML.length ?? -1);
  console.log('  root innerHTML length:', rootLen);
  if (errors.length) console.log('  errors so far:\n    ' + errors.join('\n    '));

  const shot = async (name) => {
    await page.screenshot({ path: resolve(OUT, `${name}.png`), fullPage: true });
    console.log('  ✓', name);
  };
  const click = async (name) => {
    try { await page.getByRole('button', { name }).first().click({ timeout: 4000 }); }
    catch { console.log('  ✗ could not click:', name); }
  };

  await shot('01-sound'); // assistant tab opens on the sound + upload widget
  await click('Analyze this sound');
  await page.waitForTimeout(1000);
  await shot('02-question'); // diagnosis card + first question
  await click('Only while braking');
  await page.waitForTimeout(1000);
  await shot('03-question-2');
  await click('A pulse in the brake pedal');
  await page.waitForTimeout(1000);
  await shot('04-recommendation');
  await click('Vehicle');
  await page.waitForTimeout(300);
  await shot('05-vehicle');

  console.log(errors.length ? '\nconsole errors:\n  ' + errors.join('\n  ') : '\n✓ no console errors');
  await ctx.close();
  console.log('\ndone →', OUT, '\n');
}

main().catch((err) => { console.error('snapshot failed:', err); process.exit(1); });
