/* Online-Speicher der Lern-App: legt verschluesselte Lernstaende als Dateien ab.
   Der Server kennt weder Name noch E-Mail noch Inhalt: die App verschluesselt auf dem Geraet mit dem persoenlichen Code,
   hierher kommen nur eine Kennung (Pruefsumme des Codes) und unlesbare Daten.
   GET ...?wait=25 antwortet erst, wenn ein anderes Geraet etwas Neues gespeichert hat (oder nach 25 Sekunden).
   /bilder: Bildlinks, die Nutzer ausdruecklich fuer andere freigeben. Nur diese sind lesbar; ohne Namen, nur Links zu
   Wikimedia und Wellcome (freie Lizenzen), nie Bilder selbst. Wer freigibt, sieht man nicht; zuruecknehmen geht jederzeit.
   Keine Abhaengigkeiten; laeuft allein (node lernstand.mjs) oder als Zusatz in einem anderen Node-Server:
     const saves = lernstand({ dir: '/data/lernstand' });
     ... if (await saves(req, res, ip)) return;                                                                       */
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const PATH = '/api/lernstand';
/* same rule as picOk in index.html */
const picOk = u => typeof u === 'string' && u.length <= 500 && /^https:\/\/(commons\.wikimedia\.org\/wiki\/Special:FilePath\/|upload\.wikimedia\.org\/wikipedia\/|iiif\.wellcomecollection\.org\/)[\w%.,~!()'*:;@&=+$\/?-]+$/.test(u);
const verOf = b => createHash('sha256').update(b).digest('hex').slice(0, 24);

export function lernstand({ dir, maxBytes = 4e6, maxTotal = 2e9, newPerHour = 20, perMinute = 300, keepDays = 730 }) {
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

  /* ---- waiting devices ---- */
  const waiting = new Map(); let waits = 0;   /* save -> functions that answer */
  const wake = id => { for (const f of [...waiting.get(id) ?? []]) f(); };
  const wait = (id, ms, req) => new Promise(done => {
    const set = waiting.get(id) ?? new Set(); waiting.set(id, set); waits++;
    const f = () => { clearTimeout(t); set.delete(f); if (!set.size) waiting.delete(id); waits--; req.socket.off('close', f); done(); };
    const t = setTimeout(f, ms); set.add(f); req.socket.on('close', f);
  });

  /* ---- shared pictures: one file per sharer {dataset: {key: [{url, caption, credit}]}}, answered as one list ---- */
  const PD = join(dir, 'bilder'), WEG = join(PD, 'weg.json'), HIDE = 2;
  const json = f => { try { return JSON.parse(readFileSync(f, 'utf8')); } catch { return null; } };
  const put = (f, x) => { mkdirSync(PD, { recursive: true }); writeFileSync(f + '.tmp', x); renameSync(f + '.tmp', f); };
  const sharers = () => { try { return readdirSync(PD).filter(isSave); } catch { return []; } };
  let all = null;
  const allPics = () => {
    if (all) return all;
    const out = new Map(), gone = new Map(Object.entries(json(WEG) ?? {}));
    for (const f of sharers()) for (const [t, o] of Object.entries(json(join(PD, f)) ?? {})) for (const [k, l] of Object.entries(o)) for (const i of l) {
      if ((gone.get(i.url)?.length ?? 0) >= HIDE) continue;
      const m = out.get(t) ?? new Map(), u = m.get(k) ?? new Map(), x = u.get(i.url);
      out.set(t, m); m.set(k, u); if (x) x.n++; else u.set(i.url, { ...i, n: 1 });
    }
    const pics = Object.fromEntries([...out].map(([t, m]) => [t, Object.fromEntries([...m].map(([k, u]) => [k, [...u.values()].sort((a, b) => b.n - a.n).slice(0, 6)]))]));
    const b = Buffer.from(JSON.stringify({ type: 'wg-pics', pics }));
    return all = { b, v: verOf(b) };
  };
  /* takes only what is expected, everything else is dropped */
  const cleanPics = j => {
    const out = {}; let n = 0; const str = (x, l) => typeof x === 'string' ? x.replace(/\s+/g, ' ').trim().slice(0, l) : '';
    if (!j || typeof j !== 'object' || Array.isArray(j)) return null;
    for (const [t, o] of Object.entries(j)) {
      if (!/^[A-Z][\w &(),-]{2,79}$/.test(t) || !o || typeof o !== 'object') continue;
      for (const [k, l] of Object.entries(o)) {
        if (!/^[ne]:./.test(k) || k.length > 300 || !Array.isArray(l)) continue;
        const g = l.filter(i => i && picOk(i.url)).slice(0, 6).map(i => ({ url: i.url, caption: str(i.caption, 200), credit: str(i.credit, 300) }));
        if (g.length && (n += g.length) <= 4000) (out[t] ??= {})[k] = g;
      }
    }
    return out;
  };
  const body = async (req, max) => { const p = []; let n = 0; for await (const c of req) { n += c.length; if (n > max) { req.destroy(); return null; } p.push(c); } return Buffer.concat(p); };
  const pictures = async (req, res, rest, ip, end) => {
    if (!rest) {
      if (req.method !== 'GET') return end(405);
      const a = allPics();
      return String(req.headers['x-version'] ?? '') === a.v ? end(204, undefined, { 'x-version': a.v }) : end(200, a.b, { 'x-version': a.v, 'content-type': 'application/json' });
    }
    const [id, weg] = rest.split('/'); if (!isSave(id) || (weg && weg !== 'weg')) return end(400);
    const f = join(PD, id);
    if (req.method === 'DELETE') { rmSync(f, { force: true }); all = null; return end(204); }
    if (req.method !== 'PUT') return end(405);
    const b = await body(req, 1e6); if (!b) return true;
    if (weg) {   /* "not suitable": from two people on, nobody gets it any more */
      const u = b.toString('utf8'), g = json(WEG) ?? {}; if (!picOk(u)) return end(400);
      if (!Object.hasOwn(g, u) && Object.keys(g).length >= 5000) return end(507);
      const l = Object.hasOwn(g, u) ? g[u] : []; if (!l.includes(id) && l.length < HIDE) { g[u] = [...l, id]; put(WEG, JSON.stringify(g)); all = null; }
      return end(204);
    }
    let j; try { j = cleanPics(JSON.parse(b.toString('utf8'))); } catch { j = null; }
    if (!j) return end(400);
    const l = sharers(); if (!l.includes(id) && (l.length >= 5000 || !count(ip, true))) return end(429);
    put(f, JSON.stringify(j)); all = null; return end(204);
  };

  return async (req, res, ip = req.socket.remoteAddress ?? '') => {
    const url = new URL(req.url ?? '/', 'http://x'), path = url.pathname;
    if (path !== PATH && !path.startsWith(PATH + '/')) return false;
    const head = {
      'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET, PUT, DELETE', 'access-control-allow-headers': 'x-version',
      'access-control-expose-headers': 'x-version, x-wait', 'access-control-max-age': '86400', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff',
    };
    const end = (status, body, more) => { res.writeHead(status, { ...head, 'content-type': 'application/octet-stream', ...more }); res.end(body); return true; };
    if (req.method === 'OPTIONS') return end(204);
    if (!count(ip)) return end(429);
    if (path === PATH) return end(200, 'ok', { 'content-type': 'text/plain' });
    const id = path.slice(PATH.length + 1), want = String(req.headers['x-version'] ?? '');
    if (id === 'bilder' || id.startsWith('bilder/')) return pictures(req, res, id.slice(7), ip, end);
    if (!isSave(id)) return end(400);

    const sec = Math.min(25, Number(url.searchParams.get('wait')) || 0);
    if (req.method === 'GET' && sec > 0) {   /* only tells the version; the device then fetches as usual */
      const now = () => { const b = read(id); return b ? verOf(b) : 'new'; };
      if (now() === want && waits < 2000) await wait(id, sec * 1000, req);
      return end(204, undefined, { 'x-version': now(), 'x-wait': '1' });
    }
    if (req.method === 'GET') {
      const b = read(id); if (!b) return end(404);
      const v = verOf(b), now = new Date(); utimesSync(file(id), now, now);
      return v === want ? end(204, undefined, { 'x-version': v }) : end(200, b, { 'x-version': v });
    }
    if (req.method === 'DELETE') {
      const b = read(id); if (b) { rmSync(file(id), { force: true }); total -= b.length; wake(id); }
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
    writeFileSync(tmp, b); renameSync(tmp, file(id)); total += b.length - (old ? old.length : 0); wake(id);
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
