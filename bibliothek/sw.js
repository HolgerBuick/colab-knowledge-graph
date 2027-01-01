/* Service Worker der Lern-App: Offline-Betrieb und "Neue Version"-Hinweis.
   VERSION wird von stamp_sw.py aus den App-Dateien berechnet (nicht von Hand aendern). */
const VERSION='stamp:c5d7f6af78';
const SHELL=['./','index.html','de.html','manifest.webmanifest','manifest-de.webmanifest','icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png'];
const SHELL_CACHE='bib-shell-'+VERSION, DATA_CACHE='wg-data';
self.addEventListener('install',e=>{
  /* kein skipWaiting: die Seite zeigt "Neue Version" und fragt, wann umgeschaltet wird */
  e.waitUntil(caches.open(SHELL_CACHE).then(c=>c.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})))));
});
self.addEventListener('activate',e=>{
  e.waitUntil((async()=>{
    for(const k of await caches.keys()) if(k.startsWith('bib-shell-')&&k!==SHELL_CACHE) await caches.delete(k);
    /* Kopien von den Adressen, unter denen die Buecher frueher lagen */
    const alt=new URL('datasets/',self.registration.scope).href, c=await caches.open(DATA_CACHE);
    for(const q of await c.keys()) if(q.url.startsWith(alt)||q.url.includes('/chronoglobe/lernen/')) await c.delete(q);
    await self.clients.claim();
  })());
});
self.addEventListener('message',e=>{if(e.data==='skip')self.skipWaiting()});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);if(u.origin!==location.origin)return;
  const rel=u.pathname.slice(new URL('./',self.registration.scope).pathname.length);
  if(u.pathname.startsWith(new URL('../buecher/',self.registration.scope).pathname)){
    /* das gemeinsame Regal (Buecher und Zugaben): erst Netz (aktuell), sonst die zuletzt gesehene Kopie */
    e.respondWith((async()=>{
      try{const n=await fetch(r,{cache:'no-store'});if(n.ok){const c=await caches.open(DATA_CACHE);c.put(r,n.clone())}return n}
      catch(err){const m=await caches.match(r);if(m)return m;throw err}
    })());
    return;
  }
  if(r.mode==='navigate'||SHELL.includes(rel||'./')){
    e.respondWith(caches.open(SHELL_CACHE).then(async c=>(await c.match(r,{ignoreSearch:true}))||fetch(r).catch(async()=>(await c.match('index.html'))||Response.error())));
  }
});
