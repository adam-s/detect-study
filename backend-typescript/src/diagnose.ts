// Port of backend/app/diagnose.py — run the SAME predict.py (CLAP) as a subprocess, with a
// canned fallback so the demo never stalls on a cold model.
import { spawn } from 'node:child_process';
import { basename } from 'node:path';
import { fileURLToPath } from 'node:url';
import { appendDebugLog, DEBUG } from './debug.js';

const SOUND_DIR = fileURLToPath(new URL('../../sound-diagnostics/', import.meta.url));
const PREDICT = 'app/predict.py';

export type DiagnosisResult = {
  file: string;
  fault_probability: number;
  verdict: string;
  engine_knock_probability: number;
  top_causes: Array<{ part: string; p: number; note: string }>;
};

const CANNED = {
  fault_probability: 0.82,
  verdict: 'likely fault',
  engine_knock_probability: 0.05,
  top_causes: [
    { part: 'brakes', p: 0.71, note: 'worn brake pads/rotors - inspect brakes' },
    { part: 'belt', p: 0.12, note: 'serpentine/accessory belt or tensioner' },
    { part: 'accessories', p: 0.06, note: 'alternator / starter / battery / A-C' },
  ],
};

/** Run predict.py as a subprocess; fall back to a canned result on any failure. */
export function diagnose(wavPath: string): Promise<DiagnosisResult> {
  return new Promise((resolve) => {
    const fallback = (): DiagnosisResult => ({ file: basename(wavPath), ...CANNED });
    let settled = false;
    const finish = (r: DiagnosisResult) => { if (!settled) { settled = true; resolve(r); } };

    DEBUG('diagnose', 'spawning predict.py', () => ({ wav: basename(wavPath), cwd: SOUND_DIR }));
    let proc: ReturnType<typeof spawn>;
    try {
      proc = spawn('uv', ['run', PREDICT, wavPath, '--json'], { cwd: SOUND_DIR });
    } catch {
      DEBUG('diagnose', 'spawn threw → fallback');
      return finish(fallback());
    }
    const timer = setTimeout(() => {
      DEBUG('diagnose', 'predict.py timed out → fallback');
      proc.kill();
      finish(fallback());
    }, 180_000);

    let out = '';
    proc.stdout?.on('data', (d) => { out += d.toString(); });
    // Forward the child's own [DEBUG] lines (stderr) into the convergent log.
    proc.stderr?.on('data', (d) => {
      for (const raw of d.toString().split('\n')) {
        const clean = raw.replace(/\x1b\[[0-9;]*m/g, '').trimEnd();
        if (clean.includes('[DEBUG]')) appendDebugLog(clean);
      }
    });
    proc.on('error', () => { clearTimeout(timer); DEBUG('diagnose', 'predict.py error → fallback'); finish(fallback()); });
    proc.on('close', (code) => {
      clearTimeout(timer);
      if (code === 0) {
        try {
          const result: DiagnosisResult = JSON.parse(out);
          DEBUG('diagnose', 'live result', () => ({ verdict: result.verdict, p: result.fault_probability }));
          return finish(result);
        } catch { /* bad output → fallback */ }
      }
      DEBUG('diagnose', 'non-zero exit or bad output → fallback', () => ({ code }));
      finish(fallback());
    });
  });
}
