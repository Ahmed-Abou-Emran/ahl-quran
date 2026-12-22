// Offline cache for أهل القرآن. Everything but LAZY is stored at install, so the app works offline after its first open.
// Shell (index.html, manifest, icons): network first with a 3 s limit, cache as fallback.
// Data files (books, Qur'an text) and the app's own fonts (fonts/*.woff2): cache first, each stored under a fingerprint of its content (H, written at build time),
// in a cache that survives app updates; after a content change only the changed files are fetched again.
// LAZY (the tafsir files, when they are large in all) are left out of the install and stored the first time the app asks for one.
const V='aq-shell-__VER__',C='aq-data';
const H=__HASHES__;
const LAZY=new Set(__LAZY__);
const SHELL=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png'];
const base=()=>new URL(self.registration.scope).pathname;
const keyOf=u=>{const rel=u.pathname.slice(base().length);return H[rel]?new URL(rel+'?h='+H[rel],self.registration.scope).href:null};
self.addEventListener('install',e=>{e.waitUntil((async()=>{
  const s=await caches.open(V);await s.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})));
  const c=await caches.open(C);
  for(const rel of Object.keys(H)){if(LAZY.has(rel))continue;const key=new URL(rel+'?h='+H[rel],self.registration.scope).href;if(await c.match(key))continue;
    try{const res=await fetch(new Request(rel,{cache:'reload'}));if(res.ok)await c.put(key,res)}catch(e){}}
  await self.skipWaiting()})())});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k!==V&&k!==C)await caches.delete(k);
  const c=await caches.open(C);
  for(const r of await c.keys()){const u=new URL(r.url);if(u.origin===self.location.origin&&keyOf(u)!==u.href)await c.delete(r)}
  await self.clients.claim()})())});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
  if(u.origin===location.origin){
    if(u.pathname.includes('/data/')||u.pathname.includes('/fonts/')){const key=keyOf(u);
      e.respondWith(caches.open(C).then(c=>(key?c.match(key):Promise.resolve(null)).then(m=>m||fetch(r,{cache:'no-cache'}).then(res=>{if(res.ok&&key)return c.put(key,res.clone()).then(()=>res,()=>res);return res}))));return}
    const net=fetch(r).then(res=>{if(res.ok){const c=res.clone();caches.open(V).then(x=>x.put(r,c))}return res});
    const cached=()=>caches.match(r,{ignoreSearch:true}).then(m=>m||(r.mode==='navigate'?caches.match('./index.html'):null));
    e.waitUntil(net.catch(()=>{}));
    e.respondWith(Promise.race([net.catch(()=>null),new Promise(ok=>setTimeout(ok,3000,null))]).then(res=>res||cached().then(m=>m||net)));return}
  if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){
    e.respondWith(caches.open(C).then(c=>c.match(r).then(m=>{const f=fetch(r).then(res=>{if(res.ok||res.type==='opaque')c.put(r,res.clone());return res}).catch(()=>m);return m||f})))}
});
