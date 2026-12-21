// usage: node check.mjs <site dir> [shotdir]
import {spawn} from 'child_process';import fs from 'fs';import path from 'path';import http from 'http';
const dir=path.resolve(process.argv[2]);const shots=process.argv[3];let failed=0;
const res=(name,ok,why='')=>{console.log((ok?'PASS ':'FAIL ')+name+(why?' — '+why:''));if(!ok)failed++};
const page='<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'+fs.readFileSync(path.join(dir,'index.html'),'utf8')+'</body></html>';
const RAW=process.env.RAW,SBMOCK=process.env.SBMOCK;const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.json':'application/json','.webmanifest':'application/manifest+json','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=decodeURIComponent(new URL(q.url,'http://x').pathname);if(p==='/'||p==='/index.html'){let h=RAW?fs.readFileSync(path.join(dir,'index.html'),'utf8'):page;if(SBMOCK)h=h.replace('https://izstwwixuhhtvzctlkce.supabase.co',SBMOCK);r.writeHead(200,{'content-type':'text/html; charset=utf-8'});r.end(h);return}
  const f=path.join(dir,p);if(!fs.existsSync(f)){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));const port=srv.address().port;
const cdp=9700+Math.floor(Math.random()*200),prof=fs.mkdtempSync('/private/tmp/claude-501/acheck-');
const chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--disable-gpu','--no-first-run','--mute-audio','--remote-debugging-port='+cdp,'--user-data-dir='+prof,'about:blank'],{stdio:'ignore'});
const W=ms=>new Promise(r=>setTimeout(r,ms));
const done=async code=>{try{chrome.kill()}catch(e){}srv.close();await W(500);try{fs.rmSync(prof,{recursive:true,force:true})}catch(e){}process.exit(code)};
try{
  let tabs=null;for(let i=0;i<100&&!tabs;i++){try{tabs=await (await fetch(`http://127.0.0.1:${cdp}/json`)).json()}catch(e){await W(100)}}
  const t=tabs.find(x=>x.type==='page');const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let n=0;const pend={},errs=[];
  ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id&&pend[d.id]){pend[d.id](d.result);delete pend[d.id]}
    else if(d.method==='Runtime.exceptionThrown')errs.push(d.params.exceptionDetails.exception?.description||d.params.exceptionDetails.text)
    else if(d.method==='Log.entryAdded'&&d.params.entry.level==='error'&&!/favicon|fonts\.g/.test(d.params.entry.url||''))errs.push(d.params.entry.text)};
  const call=(method,params={})=>new Promise(r=>{const id=++n;pend[id]=r;ws.send(JSON.stringify({id,method,params}))});
  const ev=async x=>{const r=await call('Runtime.evaluate',{expression:`(async()=>{${x}})()`,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)errs.push(r.exceptionDetails.exception?.description);return r.result?.value};
  const shot=async name=>{if(!shots)return;const r=await call('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(shots,name+'.png'),Buffer.from(r.data,'base64'))};
  await call('Runtime.enable');await call('Log.enable');
  const w=+(process.env.W||390);
  await call('Emulation.setDeviceMetricsOverride',{width:w,height:844,deviceScaleFactor:1,mobile:true});
  if(process.env.DARK)await call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'dark'}]});
  await call('Page.navigate',{url:`http://127.0.0.1:${port}/#home`});await W(2500);
  const books=JSON.parse(fs.readFileSync(path.join(dir,'data/books.json'),'utf8'));
  const steps=process.env.STEPSF?JSON.parse(fs.readFileSync(process.env.STEPSF,'utf8')):[];
  const routes=process.env.NOROUTES?[]:[['home','.task'],['library','.book'],['b-tibyan','.rlist a'],['b-ibnkathir','.rlist a'],['r-'+books[0].readings[2].id,'.reading p'],['r-'+books[2].readings[5].id,'.reading p'],['wird','.chip'],['hifz','.seg'],['find','#q'],['saved','h1'],['about','h1']];
  for(const [route,need] of routes){
    errs.length=0;await ev(`location.hash='#${route}'`);await W(900);
    const r=await ev(`const v=document.querySelector('#view');return {n:document.querySelectorAll('${need}').length,txt:v?v.textContent:'',over:document.documentElement.scrollWidth>innerWidth}`);
    res('#'+route,r&&r.n>0&&!/تعذّر/.test(r.txt)&&!r.over&&!errs.length,r?(r.n?'':'nothing rendered ')+(r.over?'horizontal overflow ':'')+errs.join(' | '):'no answer');
    await shot(route.slice(0,14));
  }
  for(const [name,code] of steps){errs.length=0;if(code==='OFFLINE'){await call('Network.enable');await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});res('step offline',true);continue}if(code==='RELOAD'){await call('Page.reload',{});await W(3000);res('step reload',true);continue}const v=await ev(code);await W(900);res('step '+name,!errs.length,JSON.stringify(v)+' '+errs.join(' | '));await shot('step-'+name)}
}catch(e){res('browser run',false,String(e))}
console.log(failed?failed+' check(s) failed':'all checks passed');done(failed?1:0);
