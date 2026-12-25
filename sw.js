// Offline cache for أهل القرآن. Everything but LAZY is stored at install, so the app works offline after its first open.
// Shell (index.html, manifest, icons): network first with a 3 s limit, cache as fallback.
// Data files (books, Qur'an text) and the app's own fonts (fonts/*.woff2): cache first, each stored under a fingerprint of its content (H, written at build time),
// in a cache that survives app updates; after a content change only the changed files are fetched again.
// LAZY (the tafsir files, when they are large in all) are left out of the install and stored the first time the app asks for one.
const V='aq-shell-96a945097f',C='aq-data';
const H={"data/ajurri.json": "160389583b", "data/books.json": "e959e4267a", "data/ibnkathir.json": "0422e67df4", "data/jami.json": "bb3a2ee408", "data/quran.json": "4da1b4bfe4", "data/riyad.json": "4ba4b5fddf", "data/tibyan.json": "b9ab20e800", "data/topics.json": "bab6e0f82c", "data/tuhfa.json": "94774ebbc0", "data/uddah.json": "6133afe4bd", "data/zad.json": "92a3577974", "data/tafsir/1.json": "c9ec261734", "data/tafsir/10.json": "c5bd2e2cb9", "data/tafsir/11.json": "a0c0a33f58", "data/tafsir/12.json": "ff57d2b522", "data/tafsir/13.json": "48e23e72f6", "data/tafsir/14.json": "dfbdfbe10c", "data/tafsir/15.json": "b708d6c361", "data/tafsir/16.json": "0854e3043d", "data/tafsir/17.json": "eec9bb4b14", "data/tafsir/18.json": "b20b886966", "data/tafsir/19.json": "a7d7b7803f", "data/tafsir/2.json": "a00e12ec77", "data/tafsir/20.json": "af891f663f", "data/tafsir/21.json": "ee0747f999", "data/tafsir/22.json": "75e9076377", "data/tafsir/23.json": "b65d9d606b", "data/tafsir/24.json": "bdc80faf4d", "data/tafsir/25.json": "f1d3f6273c", "data/tafsir/26.json": "72baaeeb05", "data/tafsir/27.json": "56535d66fe", "data/tafsir/28.json": "304a537e69", "data/tafsir/29.json": "f4b1ed1caa", "data/tafsir/3.json": "c9237f3f14", "data/tafsir/30.json": "f80d51e17c", "data/tafsir/4.json": "5f7a107245", "data/tafsir/5.json": "f04f02c14a", "data/tafsir/6.json": "1c32bc16c4", "data/tafsir/7.json": "97c7eb040b", "data/tafsir/8.json": "db58d33697", "data/tafsir/9.json": "caf69676e3", "fonts/amiri-quran-400-arabic.woff2": "bf754104cc", "fonts/amiri-quran-400-latin.woff2": "374e3069dd", "fonts/ibm-plex-sans-arabic-400-arabic.woff2": "9f1801b4f3", "fonts/ibm-plex-sans-arabic-400-latin.woff2": "4ba1584abe", "fonts/ibm-plex-sans-arabic-500-arabic.woff2": "cf5bfd34cf", "fonts/ibm-plex-sans-arabic-500-latin.woff2": "ce4a692203", "fonts/ibm-plex-sans-arabic-600-arabic.woff2": "dd5a31c4f6", "fonts/ibm-plex-sans-arabic-600-latin.woff2": "84fde742a5", "fonts/noto-naskh-arabic-400-arabic.woff2": "000c4e882e", "fonts/noto-naskh-arabic-400-latin.woff2": "29b1d788ea", "fonts/reem-kufi-500-arabic.woff2": "70e113e4d2", "fonts/reem-kufi-500-latin.woff2": "ac55a9ac1c"};
const LAZY=new Set(["data/tafsir/1.json", "data/tafsir/10.json", "data/tafsir/11.json", "data/tafsir/12.json", "data/tafsir/13.json", "data/tafsir/14.json", "data/tafsir/15.json", "data/tafsir/16.json", "data/tafsir/17.json", "data/tafsir/18.json", "data/tafsir/19.json", "data/tafsir/2.json", "data/tafsir/20.json", "data/tafsir/21.json", "data/tafsir/22.json", "data/tafsir/23.json", "data/tafsir/24.json", "data/tafsir/25.json", "data/tafsir/26.json", "data/tafsir/27.json", "data/tafsir/28.json", "data/tafsir/29.json", "data/tafsir/3.json", "data/tafsir/30.json", "data/tafsir/4.json", "data/tafsir/5.json", "data/tafsir/6.json", "data/tafsir/7.json", "data/tafsir/8.json", "data/tafsir/9.json"]);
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
