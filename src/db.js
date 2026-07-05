import Database from 'better-sqlite3';
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const rootDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const dataDir = join(rootDir, 'data');
mkdirSync(dataDir, { recursive: true });

export const DATA_DIR = dataDir;
export const UPLOAD_DIR = join(dataDir, 'uploads');
export const REPORT_DIR = join(dataDir, 'reports');
mkdirSync(UPLOAD_DIR, { recursive: true });
mkdirSync(REPORT_DIR, { recursive: true });

const db = new Database(join(dataDir, 'app.sqlite'));
db.pragma('journal_mode = WAL');

db.exec(`
  CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
  );

  CREATE TABLE IF NOT EXISTS reports (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    original_name  TEXT NOT NULL,
    stored_name    TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'pending',  -- pending | processing | done | error
    error_message  TEXT,
    normalized_json TEXT,   -- structured plain-English result from Claude
    pdf_name       TEXT,    -- generated readout PDF filename in REPORT_DIR
    created_at     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at     TEXT NOT NULL DEFAULT (datetime('now'))
  );
`);

export default db;
