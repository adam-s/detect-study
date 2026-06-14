import './env.js';
import { drizzle } from 'drizzle-orm/postgres-js';
import postgres from 'postgres';
import * as schema from './schema.js';

const url = process.env.DATABASE_URL;
if (!url) throw new Error('DATABASE_URL is not set (see backend-typescript/.env)');

const client = postgres(url);
export const db = drizzle(client, { schema });

/** Fetch a row by primary key or throw a 404 — the get-or-404 pattern, in one place. */
export class HttpError extends Error {
  constructor(public status: number, public detail: string) {
    super(detail);
  }
}

export async function getOr404<T>(value: T | undefined, what: string): Promise<T> {
  if (value === undefined || value === null) throw new HttpError(404, `${what} not found`);
  return value;
}
