import 'dotenv/config';
import express from 'express';
import session from 'express-session';
import betterSqlite3Store from 'better-sqlite3-session-store';
import Database from 'better-sqlite3';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DATA_DIR } from './src/db.js';
import routes from './src/routes.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const app = express();
const PORT = process.env.PORT || 3000;

if (!process.env.ANTHROPIC_API_KEY) {
  console.warn('\n⚠  ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key,\n   or reports will fail at the normalization step.\n');
}

const SqliteStore = betterSqlite3Store(session);
const sessionDb = new Database(join(DATA_DIR, 'sessions.sqlite'));

app.set('view engine', 'ejs');
app.set('views', join(__dirname, 'views'));

app.use(express.urlencoded({ extended: false }));
app.use(express.static(join(__dirname, 'public')));
app.use(
  session({
    store: new SqliteStore({ client: sessionDb, expired: { clear: true, intervalMs: 900000 } }),
    secret: process.env.SESSION_SECRET || 'dev-insecure-secret-change-me',
    resave: false,
    saveUninitialized: false,
    cookie: { httpOnly: true, sameSite: 'lax', maxAge: 1000 * 60 * 60 * 24 * 7 },
  })
);

app.use('/', routes);

app.use((err, _req, res, _next) => {
  console.error('Unhandled error:', err);
  res.status(500).send('Something went wrong.');
});

app.listen(PORT, () => {
  console.log(`Pentest Report Normalizer running at http://localhost:${PORT}`);
});
