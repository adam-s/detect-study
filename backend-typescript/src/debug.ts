/**
 * Unified DEBUG logging — writes to console (cyan) AND one tailable file.
 *
 * Every DEBUG() call appends to /tmp/detect-study-debug/debug-YYYY-MM-DD.log, so logs
 * from this Node backend AND the Python subprocess it spawns can be cat'd together and
 * sorted by the leading ISO timestamp:
 *
 *   sort /tmp/detect-study-debug/debug-$(date -u +%F).log
 *
 * Enabled in development; off in production + test. Override: DEBUG_LOGGING=true|false.
 * Data is computed LAZILY — pass a factory, not an object, so disabled logging is free.
 *
 * Node-only (`node:fs`). Mirrors backend/app/debug.py line-for-line so the two converge.
 */
import { appendFile, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

export const DEBUG_DIR = '/tmp/detect-study-debug';

function isDebugEnabled(): boolean {
  const env = globalThis.process?.env;
  if (env?.DEBUG_LOGGING === 'true') return true;
  if (env?.DEBUG_LOGGING === 'false') return false;
  return env?.NODE_ENV !== 'production' && env?.NODE_ENV !== 'test';
}

type DataFactory = () => Record<string, unknown>;

function ensureDir(): void {
  // Re-check every call — macOS reaps /tmp, so a cached "created" flag can lie.
  if (!existsSync(DEBUG_DIR)) mkdirSync(DEBUG_DIR, { recursive: true });
}

export function DEBUG(message: string): void;
export function DEBUG(location: string, message: string): void;
export function DEBUG(location: string, dataFactory: DataFactory): void;
export function DEBUG(location: string, message: string, dataFactory: DataFactory): void;
export function DEBUG(arg1: string, arg2?: string | DataFactory, arg3?: DataFactory): void {
  if (!isDebugEnabled()) return;

  let location: string | undefined;
  let message: string;
  let dataFactory: DataFactory | undefined;

  if (typeof arg2 === 'function') {
    location = arg1;
    message = 'debug';
    dataFactory = arg2;
  } else if (typeof arg2 === 'string') {
    location = arg1;
    message = arg2;
    dataFactory = arg3;
  } else {
    message = arg1;
  }

  let data: Record<string, unknown> | undefined;
  if (dataFactory) {
    try {
      data = dataFactory();
    } catch (e) {
      data = { _error: (e as Error).message };
    }
  }

  const timestamp = new Date().toISOString();
  const date = timestamp.split('T')[0];
  const loc = location ? `[${location}] ` : '';
  const dataStr = data ? ` ${JSON.stringify(data)}` : '';
  const line = `[${timestamp}] [DEBUG] ${loc}${message}${dataStr}`;

  // Cyan only on a real terminal; piped/CI output gets the raw line so escape
  // codes never end up inside the log file.
  const isTty = Boolean(globalThis.process?.stdout?.isTTY);
  console.log(isTty ? `\x1b[36m${line}\x1b[0m` : line);

  try {
    ensureDir();
    appendFile(join(DEBUG_DIR, `debug-${date}.log`), `${line}\n`, () => {});
  } catch {
    // file write is best-effort — never throw from a logger
  }
}

/**
 * Append a raw, already-formatted line. Used to forward a child process's own
 * `[DEBUG]` lines (read off its stderr) into the same convergent file.
 */
export function appendDebugLog(line: string): void {
  if (!isDebugEnabled()) return;
  try {
    ensureDir();
    const date = new Date().toISOString().split('T')[0];
    appendFile(join(DEBUG_DIR, `debug-${date}.log`), `${line}\n`, () => {});
  } catch {
    // best-effort
  }
}

/** Read a day's debug log (for tests / a tailer). Returns '' if none exists. */
export function readDebugLog(date = new Date().toISOString().split('T')[0]): string {
  const path = join(DEBUG_DIR, `debug-${date}.log`);
  try {
    return existsSync(path) ? readFileSync(path, 'utf8') : '';
  } catch {
    return '';
  }
}
