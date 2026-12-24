/* Online-Speicher der Lern-App: legt verschluesselte Lernstaende als Dateien ab.
   Der Server kennt weder Name noch E-Mail noch Inhalt: die App verschluesselt auf dem Geraet mit dem persoenlichen Code,
   hierher kommen nur eine Kennung (Pruefsumme des Codes) und unlesbare Daten.
   Keine Abhaengigkeiten; laeuft allein (node lernstand.mjs) oder als Zusatz in einem anderen Node-Server:
     const saves = lernstand({ dir: '/data/lernstand' });
     ... if (await saves(req, res, ip)) return;                                                                       */
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const PATH = '/api/lernstand';
const verOf = b => createHash('sha256').update(b).digest('hex').slice(0, 24);

export function lernstand({ dir, maxBytes = 4e6, maxTotal = 2e9, newPerHour = 20, perMinute = 120, keepDays = 730 }) {
  mkdirSync(dir, { recursive: true });
  const isSave = f => /^[0-9a-f]{64}$/.test(f), file = id => join(dir, id);
  let total = 0;
  /* once a day: remove what nobody has opened for two years, count the space in use */
  const tidy = () => {
    total = 0;
    for (const f of readdirSync(dir)) {
      const p = join(dir, f), s = statSync(p);
      if (!isSave(f) || Date.now() - s.mtimeMs > keepDays * 864e5) { if (isSave(f) || f.endsWith('.tmp')) rmSync(p, { force: true }); } else total += s.size;
    }
  };
  tidy(); setInterval(() => { try { tidy(); } catch (e) { console.error('lernstand', e.message); } }, 864e5).unref();
  const seen = new Map();   /* address -> [minute, requests, hour, new saves] */
  setInterval(() => seen.clear(), 36e5).unref();
  const count = (ip, isNew) => {
    const m = Math.floor(Date.now() / 6e4), h = Math.floor(m / 60), r = seen.get(ip) ?? [m, 0, h, 0];
    if (r[0] !== m) { r[0] = m; r[1] = 0; }
    if (r[2] !== h) { r[2] = h; r[3] = 0; }
    seen.set(ip, r);
    return isNew ? ++r[3] <= newPerHour : ++r[1] <= perMinute;
  };
  const read = id => { try { return readFileSync(file(id)); } catch { return null; } };

  return async (req, res, ip = req.socket.remoteAddress ?? '') => {
    const path = new URL(req.url ?? '/', 'http://x').pathname;
    if (path !== PATH && !path.startsWith(PATH + '/')) return false;
    const head = {
      'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET, PUT, DELETE', 'access-control-allow-headers': 'x-version',
      'access-control-expose-headers': 'x-version', 'access-control-max-age': '86400', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff',
    };
    const end = (status, body, more) => { res.writeHead(status, { ...head, 'content-type': 'application/octet-stream', ...more }); res.end(body); return true; };
    if (req.method === 'OPTIONS') return end(204);
    if (!count(ip)) return end(429);
    if (path === PATH) return end(200, 'ok', { 'content-type': 'text/plain' });
    const id = path.slice(PATH.length + 1), want = String(req.headers['x-version'] ?? '');
    if (!isSave(id)) return end(400);

    if (req.method === 'GET') {
      const b = read(id); if (!b) return end(404);
      const v = verOf(b), now = new Date(); utimesSync(file(id), now, now);
      return v === want ? end(204, undefined, { 'x-version': v }) : end(200, b, { 'x-version': v });
    }
    if (req.method === 'DELETE') {
      const b = read(id); if (b) { rmSync(file(id), { force: true }); total -= b.length; }
      return end(204);
    }
    if (req.method !== 'PUT') return end(405);
    /* too large: read on without keeping it, so that the sender gets the answer; far too large: hang up */
    let parts = [], n = 0;
    for await (const c of req) { n += c.length; if (n > maxBytes * 4) { req.destroy(); return true; } if (n > maxBytes) parts = []; else parts.push(c); }
    if (n > maxBytes) return end(413);
    if (!n) return end(400);
    /* from here on nothing waits, so two devices can never slip in between checking and writing */
    const b = Buffer.concat(parts), old = read(id);
    /* x-version: the version the sender has worked in; "new" for a first save. Anything else is refused, the app then merges and tries again */
    if (want !== (old ? verOf(old) : 'new')) return end(409);
    if (!old && !count(ip, true)) return end(429);
    if (total + b.length > maxTotal) return end(507);
    const tmp = file(id) + '.tmp';
    writeFileSync(tmp, b); renameSync(tmp, file(id)); total += b.length - (old ? old.length : 0);
    return end(204, undefined, { 'x-version': verOf(b) });
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const saves = lernstand({ dir: process.env.DIR ?? 'lernstand-data' });
  /* behind a web server (PROXY=1) that one names the visitor, last in the list */
  const ipOf = req => (process.env.PROXY && String(req.headers['x-forwarded-for'] ?? '').split(',').pop().trim()) || req.socket.remoteAddress;
  for (const g of ['SIGTERM', 'SIGINT']) process.on(g, () => process.exit(0));   /* files are written in one go, nothing is half done */
  const s = createServer(async (req, res) => {
    try { if (!(await saves(req, res, ipOf(req)))) { res.writeHead(404); res.end(); } } catch (e) { console.error(e.message); if (!res.headersSent) res.writeHead(500); res.end(); }
  }).listen(Number(process.env.PORT ?? 3100), process.env.HOST ?? '127.0.0.1', () => console.log('port ' + s.address().port));
}
