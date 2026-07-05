import { Router } from 'express';
import multer from 'multer';
import { randomBytes } from 'node:crypto';
import { join, extname } from 'node:path';
import { createReadStream } from 'node:fs';
import db, { UPLOAD_DIR, REPORT_DIR } from './db.js';
import { createUser, verifyUser, validateCredentials, findUserByEmail, requireAuth } from './auth.js';
import { extractText, SUPPORTED_EXTENSIONS } from './parse.js';
import { normalizeReport } from './normalize.js';
import { generatePdf, buildReportHtml } from './report.js';

const router = Router();

const storage = multer.diskStorage({
  destination: (_req, _file, cb) => cb(null, UPLOAD_DIR),
  filename: (_req, file, cb) =>
    cb(null, `${Date.now()}-${randomBytes(6).toString('hex')}${extname(file.originalname).toLowerCase()}`),
});
const upload = multer({
  storage,
  limits: { fileSize: 25 * 1024 * 1024 }, // 25 MB
  fileFilter: (_req, file, cb) => {
    const ext = extname(file.originalname).toLowerCase();
    if (SUPPORTED_EXTENSIONS.includes(ext)) return cb(null, true);
    cb(new Error(`Unsupported file type "${ext}". Allowed: ${SUPPORTED_EXTENSIONS.join(', ')}`));
  },
});

// ---- Background processing pipeline ----------------------------------------
async function processReport(reportId, filePath, originalName) {
  const setStatus = db.prepare(
    "UPDATE reports SET status=?, error_message=?, normalized_json=?, pdf_name=?, updated_at=datetime('now') WHERE id=?"
  );
  try {
    db.prepare("UPDATE reports SET status='processing', updated_at=datetime('now') WHERE id=?").run(reportId);
    const { text } = await extractText(filePath, originalName);
    const normalized = await normalizeReport(text);
    const pdfName = await generatePdf(normalized, {
      originalName,
      date: new Date().toISOString().slice(0, 10),
    });
    setStatus.run('done', null, JSON.stringify(normalized), pdfName, reportId);
  } catch (err) {
    console.error(`[report ${reportId}] processing failed:`, err);
    setStatus.run('error', err.message || 'Unknown error', null, null, reportId);
  }
}

// ---- Auth pages -------------------------------------------------------------
router.get('/', (req, res) => {
  if (req.session?.userId) return res.redirect('/dashboard');
  res.redirect('/login');
});

router.get('/register', (req, res) => res.render('register', { error: null }));
router.post('/register', async (req, res) => {
  const { email, password } = req.body;
  const err = validateCredentials(email, password);
  if (err) return res.status(400).render('register', { error: err });
  if (findUserByEmail(email)) return res.status(400).render('register', { error: 'That email is already registered.' });
  try {
    const user = await createUser(email, password);
    req.session.userId = user.id;
    req.session.email = user.email;
    res.redirect('/dashboard');
  } catch (e) {
    console.error('register error', e);
    res.status(500).render('register', { error: 'Could not create the account. Please try again.' });
  }
});

router.get('/login', (req, res) => res.render('login', { error: null }));
router.post('/login', async (req, res) => {
  const { email, password } = req.body;
  const user = await verifyUser(email || '', password || '');
  if (!user) return res.status(401).render('login', { error: 'Invalid email or password.' });
  req.session.userId = user.id;
  req.session.email = user.email;
  res.redirect('/dashboard');
});

router.post('/logout', (req, res) => {
  req.session.destroy(() => res.redirect('/login'));
});

// ---- Dashboard --------------------------------------------------------------
router.get('/dashboard', requireAuth, (req, res) => {
  const reports = db
    .prepare('SELECT id, original_name, status, error_message, created_at FROM reports WHERE user_id=? ORDER BY id DESC')
    .all(req.session.userId);
  res.render('dashboard', {
    email: req.session.email,
    reports,
    processing: reports.some((r) => r.status === 'pending' || r.status === 'processing'),
    uploadError: null,
  });
});

// ---- Upload -----------------------------------------------------------------
router.post('/upload', requireAuth, (req, res) => {
  upload.single('report')(req, res, (err) => {
    if (err) {
      const reports = db
        .prepare('SELECT id, original_name, status, error_message, created_at FROM reports WHERE user_id=? ORDER BY id DESC')
        .all(req.session.userId);
      return res.status(400).render('dashboard', {
        email: req.session.email,
        reports,
        processing: false,
        uploadError: err.message,
      });
    }
    if (!req.file) return res.redirect('/dashboard');

    const info = db
      .prepare("INSERT INTO reports (user_id, original_name, stored_name, status) VALUES (?, ?, ?, 'pending')")
      .run(req.session.userId, req.file.originalname, req.file.filename);

    // Kick off processing in the background; the dashboard polls for status.
    processReport(info.lastInsertRowid, join(UPLOAD_DIR, req.file.filename), req.file.originalname);

    res.redirect('/dashboard');
  });
});

// ---- View / download a finished report -------------------------------------
function loadOwnedReport(req, res) {
  const report = db.prepare('SELECT * FROM reports WHERE id=? AND user_id=?').get(req.params.id, req.session.userId);
  if (!report) {
    res.status(404).send('Report not found.');
    return null;
  }
  return report;
}

router.get('/reports/:id', requireAuth, (req, res) => {
  const report = loadOwnedReport(req, res);
  if (!report) return;
  if (report.status !== 'done' || !report.normalized_json) {
    return res.redirect('/dashboard');
  }
  const data = JSON.parse(report.normalized_json);
  res.send(buildReportHtml(data, { originalName: report.original_name, date: report.created_at?.slice(0, 10) }));
});

router.get('/reports/:id/pdf', requireAuth, (req, res) => {
  const report = loadOwnedReport(req, res);
  if (!report) return;
  if (report.status !== 'done' || !report.pdf_name) {
    return res.status(409).send('The PDF for this report is not ready yet.');
  }
  const safeName = (report.original_name || 'report').replace(/[^\w.-]+/g, '_').replace(/\.[^.]+$/, '');
  res.setHeader('Content-Type', 'application/pdf');
  res.setHeader('Content-Disposition', `attachment; filename="${safeName}-readout.pdf"`);
  createReadStream(join(REPORT_DIR, report.pdf_name)).pipe(res);
});

export default router;
