// Offline cache for أهل القرآن. Everything is stored at install, so the app works offline after its first open.
// Shell (index.html, manifest, icons): network first with a 3 s limit, cache as fallback.
// Data files (books, Qur'an text) and the app's own fonts (fonts/*.woff2): cache first, each stored under a fingerprint of its content (H, written at build time),
// in a cache that survives app updates; after a content change only the changed files are fetched again.
const V='aq-shell-81a308d0ad',C='aq-data';
const H={"data/ajurri.json": "160389583b", "data/books.json": "b27f944fa1", "data/ibnkathir.json": "0422e67df4", "data/quran.json": "4da1b4bfe4", "data/tibyan.json": "b9ab20e800", "fonts/amiri-quran-400-arabic.woff2": "bf754104cc", "fonts/amiri-quran-400-latin.woff2": "374e3069dd", "fonts/ibm-plex-sans-arabic-400-arabic.woff2": "9f1801b4f3", "fonts/ibm-plex-sans-arabic-400-latin.woff2": "4ba1584abe", "fonts/ibm-plex-sans-arabic-500-arabic.woff2": "cf5bfd34cf", "fonts/ibm-plex-sans-arabic-500-latin.woff2": "ce4a692203", "fonts/ibm-plex-sans-arabic-600-arabic.woff2": "dd5a31c4f6", "fonts/ibm-plex-sans-arabic-600-latin.woff2": "84fde742a5", "fonts/noto-naskh-arabic-400-arabic.woff2": "000c4e882e", "fonts/noto-naskh-arabic-400-latin.woff2": "29b1d788ea", "fonts/reem-kufi-500-arabic.woff2": "70e113e4d2", "fonts/reem-kufi-500-latin.woff2": "ac55a9ac1c"};
const SHELL=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png'];
const base=()=>new URL(self.registration.scope).pathname;
const keyOf=u=>{const rel=u.pathname.slice(base().length);return H[rel]?new URL(rel+'?h='+H[rel],self.registration.scope).href:null};
self.addEventListener('install',e=>{e.waitUntil((async()=>{
  const s=await caches.open(V);await s.addAll(SHELL.map(u=>new Request(u,{cache:'reload'})));
  const c=await caches.open(C);
  for(const rel of Object.keys(H)){const key=new URL(rel+'?h='+H[rel],self.registration.scope).href;if(await c.match(key))continue;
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
