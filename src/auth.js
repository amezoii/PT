import bcrypt from 'bcryptjs';
import db from './db.js';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateCredentials(email, password) {
  if (!email || !EMAIL_RE.test(email)) return 'Please enter a valid email address.';
  if (!password || password.length < 8) return 'Password must be at least 8 characters.';
  return null;
}

export async function createUser(email, password) {
  const hash = await bcrypt.hash(password, 12);
  const stmt = db.prepare('INSERT INTO users (email, password_hash) VALUES (?, ?)');
  const info = stmt.run(email.toLowerCase(), hash);
  return { id: info.lastInsertRowid, email: email.toLowerCase() };
}

export function findUserByEmail(email) {
  return db.prepare('SELECT * FROM users WHERE email = ?').get(email.toLowerCase());
}

export async function verifyUser(email, password) {
  const user = findUserByEmail(email);
  if (!user) return null;
  const ok = await bcrypt.compare(password, user.password_hash);
  return ok ? user : null;
}

// Express middleware: only allow authenticated users through.
export function requireAuth(req, res, next) {
  if (req.session?.userId) return next();
  return res.redirect('/login');
}
