// Load backend-typescript/.env (same Postgres + Qwen as the Python backend).
// Imported first by entry points so process.env is populated before db/agent read it.
import process from 'node:process';

try {
  process.loadEnvFile();
} catch {
  // no .env present — rely on the ambient environment
}
