#!/usr/bin/env node
// One owner-facing picture of one state: the mockup and the built screen side by side, at equal height,
// with a bold label centred over each half («Мокап» over the left, «Зроблено» over the right). No title
// line: the caption the agent-kit hook prints on top is the title (plans/discuss-readable-shots.md, point 2). No dependencies: it lays the two
// PNGs out in a throwaway page and shoots it with capture.mjs (headless Edge or Chrome).
//
// Why it exists: the owner reads pictures on a phone. A contact sheet of many screens is unreadable there,
// and a mockup and its result sent apart are hard to compare (owner, Zhratva, 2026-11-20). Agents used to
// write one-off image scripts for this.
//
// Usage: web-kit-pair --left <mockup.png> --right <app.png> --out <file.png>
//          [--left-label "<text>"] [--right-label "<text>"]
//
// Both halves keep their whole frame (each is one full phone window, never cropped); the shorter one is
// scaled up to the taller one's height. Shoot the built half at the mockup's frame extent, so it never
// reads as an empty screen. --title is still accepted and ignored. The labels are at least the picture's
// width/60 px, and the size goes into the PNG as text chunk `pair-label-px`, so the caption hook matches it. The labels default to «Мокап» and «Зроблено»,
// at most 20 characters each (owner, Zhratva, 2026-11-25: two photos glued together need two captions).
// Prints one line: "<absolute path> <width>x<height>".

import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, openSync, readSync, closeSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const LABEL_MAX = 20;
const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, a, i, all) => (a.startsWith('--') ? [...acc, [a.slice(2), all[i + 1]]] : acc), []),
);
const fail = (msg, code = 1) => { console.error(`web-kit-pair failed: ${msg}`); process.exit(code); };

if (!args.left || !args.right || !args.out || !/\.png$/i.test(args.out)) {
  console.error('Usage: web-kit-pair --left <mockup.png> --right <app.png> --out <file.png> [--left-label "<text>"] [--right-label "<text>"]');
  process.exit(2);
}
const label = (name, dflt) => {
  const v = (args[name] ?? dflt).trim();
  if (!v) fail(`--${name} is empty.`, 2);
  if (v.length > LABEL_MAX) fail(`--${name} has ${v.length} characters; keep it to ${LABEL_MAX}.`, 2);
  return v;
};
const leftLabel = label('left-label', 'Мокап');
const rightLabel = label('right-label', 'Зроблено');

// Width and height from the PNG header (IHDR follows the 8-byte signature).
function pngSize(path) {
  if (!existsSync(path)) fail(`not found: ${path}`);
  const buf = Buffer.alloc(24);
  const fd = openSync(path, 'r');
  try { readSync(fd, buf, 0, 24, 0); } finally { closeSync(fd); }
  if (buf.readUInt32BE(0) !== 0x89504e47 || buf.toString('ascii', 12, 16) !== 'IHDR') fail(`not a PNG: ${path}`);
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

const left = pngSize(resolve(args.left));
const right = pngSize(resolve(args.right));
const height = Math.max(left.h, right.h);
const leftW = Math.round((left.w * height) / left.h);
const rightW = Math.round((right.w * height) / right.h);
const gap = Math.max(8, Math.round(height / 60));
const width = leftW + gap + rightW + 2 * gap;
const labelPx = Math.max(16, Math.round(height / 32), Math.ceil(width / 60));
const labelH = labelPx * 2;
const total = labelH + height + gap;

// A PNG tEXt chunk put right after IHDR (8-byte signature + 25-byte IHDR chunk).
const CRC = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = (buf) => { let c = 0xffffffff; for (const b of buf) c = CRC[(c ^ b) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function withTextChunk(png, key, value) {
  const data = Buffer.from(`${key}\0${value}`, 'latin1');
  const body = Buffer.concat([Buffer.from('tEXt', 'ascii'), data]);
  const chunk = Buffer.alloc(12 + data.length);
  chunk.writeUInt32BE(data.length, 0);
  body.copy(chunk, 4);
  chunk.writeUInt32BE(crc32(body), 8 + data.length);
  return Buffer.concat([png.subarray(0, 33), chunk, png.subarray(33)]);
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const html = `<!doctype html><meta charset="utf-8"><style>
html,body{margin:0;background:#fff;overflow:hidden}
#p{display:inline-block;width:${width}px;background:#fff}
.r{display:flex;gap:${gap}px;padding:0 ${gap}px ${gap}px}
.h{display:flex;flex-direction:column;min-width:0}
.l{height:${labelH}px;display:flex;align-items:center;justify-content:center;font:700 ${labelPx}px system-ui,sans-serif;color:#111;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
img{display:block;height:${height}px}
</style><div id="p"><div class="r"><div class="h"><div class="l">${esc(leftLabel)}</div><img style="width:${leftW}px" src="${pathToFileURL(resolve(args.left)).href}"></div><div class="h"><div class="l">${esc(rightLabel)}</div><img style="width:${rightW}px" src="${pathToFileURL(resolve(args.right)).href}"></div></div></div>`;

const work = mkdtempSync(join(tmpdir(), 'web-kit-pair-'));
try {
  const page = join(work, 'pair.html');
  writeFileSync(page, html);
  const spec = join(work, 'spec.json');
  // Board-sized window, so capture.mjs never emulates a phone for a narrow pair.
  writeFileSync(spec, JSON.stringify({
    size: `${Math.max(width, 768)}x${total}`,
    scale: 1,
    shots: [{ name: 'pair', steps: [{ goto: pathToFileURL(page).href }], selector: '#p', fitHeight: false }],
  }));
  const capture = join(dirname(fileURLToPath(import.meta.url)), 'capture.mjs');
  const r = spawnSync(process.execPath, [capture, '--spec', spec, '--out', work], { encoding: 'utf8' });
  if (r.status !== 0) fail((r.stderr || r.stdout || 'capture.mjs failed').trim());
  const out = resolve(args.out);
  rmSync(out, { force: true });
  writeFileSync(out, withTextChunk(readFileSync(join(work, 'pair.png')), 'pair-label-px', String(labelPx)));
  const size = pngSize(out);
  console.log(`${out} ${size.w}x${size.h}`);
} finally {
  rmSync(work, { recursive: true, force: true });
}
