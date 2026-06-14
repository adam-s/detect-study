// Drizzle Kit config — used by `pnpm db:pull` to introspect the LIVE Postgres (the same DB the
// Python backend owns and seeds) so the hand-written src/schema.ts can be checked against it.
import process from 'node:process';
import { defineConfig } from 'drizzle-kit';

try {
  process.loadEnvFile();
} catch {
  /* .env is optional when DATABASE_URL is already in the environment */
}

export default defineConfig({
  schema: './src/schema.ts',
  out: './drizzle',
  dialect: 'postgresql',
  dbCredentials: { url: process.env.DATABASE_URL ?? 'postgresql://detect:detect@localhost:5432/detect' },
});
