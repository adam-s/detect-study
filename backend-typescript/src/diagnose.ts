// Port of backend/app/diagnose.py — run the SAME predict.py (CLAP) as a subprocess, with a
// canned fallback so the demo never stalls on a cold model.
import { spawn } from 'node:child_process';
import { basename } from 'node:path';
import { fileURLToPath } from 'node:url';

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

    let proc: ReturnType<typeof spawn>;
    try {
      proc = spawn('uv', ['run', PREDICT, wavPath, '--json'], { cwd: SOUND_DIR });
    } catch {
      return finish(fallback());
    }
    const timer = setTimeout(() => { proc.kill(); finish(fallback()); }, 180_000);

    let out = '';
    proc.stdout?.on('data', (d) => { out += d.toString(); });
    proc.on('error', () => { clearTimeout(timer); finish(fallback()); });
    proc.on('close', (code) => {
      clearTimeout(timer);
      if (code === 0) {
        try { return finish(JSON.parse(out)); } catch { /* bad output → fallback */ }
      }
      finish(fallback());
    });
  });
}
