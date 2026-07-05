import { readFile } from 'node:fs/promises';
import { extname } from 'node:path';
import mammoth from 'mammoth';
import { parseStringPromise } from 'xml2js';
// Import the library entry directly to avoid pdf-parse's debug harness, which
// tries to read a bundled test PDF when loaded as a top-level module (ESM).
import pdfParse from 'pdf-parse/lib/pdf-parse.js';

const MAX_TEXT_CHARS = 200_000; // guardrail so we never blow past the model context

// Turn a parsed-XML object (xml2js output) into readable indented text that
// preserves element names, attributes, and text — so scanner exports like
// Nessus (.nessus) and Burp XML keep their pluginName / severity / description.
function xmlObjToText(node, name = 'root', depth = 0, out = []) {
  const pad = '  '.repeat(depth);
  if (typeof node === 'string') {
    const t = node.trim();
    if (t) out.push(`${pad}${name}: ${t}`);
    return out;
  }
  if (Array.isArray(node)) {
    for (const item of node) xmlObjToText(item, name, depth, out);
    return out;
  }
  if (node && typeof node === 'object') {
    const attrs = node.$;
    const attrStr = attrs
      ? ' ' + Object.entries(attrs).map(([k, v]) => `${k}="${v}"`).join(' ')
      : '';
    const text = typeof node._ === 'string' ? node._.trim() : '';
    out.push(`${pad}[${name}${attrStr}]${text ? ' ' + text : ''}`);
    for (const [key, value] of Object.entries(node)) {
      if (key === '$' || key === '_') continue;
      xmlObjToText(value, key, depth + 1, out);
    }
  }
  return out;
}

async function extractXml(buffer) {
  const parsed = await parseStringPromise(buffer.toString('utf8'), {
    explicitArray: true,
    trim: true,
  });
  return xmlObjToText(parsed).join('\n');
}

/**
 * Extract plain text from an uploaded pentest report or scanner export.
 * Supports: PDF, DOCX, TXT/MD, XML (Nessus/Burp), JSON.
 * Returns { text, kind }.
 */
export async function extractText(filePath, originalName) {
  const ext = extname(originalName || filePath).toLowerCase();
  const buffer = await readFile(filePath);
  let text = '';
  let kind = ext.replace('.', '') || 'unknown';

  switch (ext) {
    case '.pdf': {
      const data = await pdfParse(buffer);
      text = data.text;
      break;
    }
    case '.docx': {
      const result = await mammoth.extractRawText({ buffer });
      text = result.value;
      break;
    }
    case '.nessus':
    case '.xml': {
      text = await extractXml(buffer);
      kind = 'xml';
      break;
    }
    case '.json': {
      // Reserialize so malformed whitespace/encoding is normalized; fall back to raw.
      const raw = buffer.toString('utf8');
      try {
        text = JSON.stringify(JSON.parse(raw), null, 2);
      } catch {
        text = raw;
      }
      break;
    }
    case '.txt':
    case '.md':
    case '.markdown':
    case '.text':
    default: {
      text = buffer.toString('utf8');
      kind = kind || 'text';
      break;
    }
  }

  text = (text || '').trim();
  if (!text) {
    throw new Error('Could not extract any text from this file. It may be empty, image-only, or corrupt.');
  }
  let truncated = false;
  if (text.length > MAX_TEXT_CHARS) {
    text = text.slice(0, MAX_TEXT_CHARS);
    truncated = true;
  }
  return { text, kind, truncated };
}

export const SUPPORTED_EXTENSIONS = [
  '.pdf', '.docx', '.txt', '.md', '.markdown', '.text', '.xml', '.nessus', '.json',
];
