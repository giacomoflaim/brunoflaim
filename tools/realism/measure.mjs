// Render prima/dopo e misure del realismo. Chrome headless via DevTools Protocol, nessuna dipendenza (Node 22+).
// Uso: python3 -m http.server 8000 --bind 127.0.0.1   (in un altro terminale, dalla radice del sito)
//      node tools/realism/measure.mjs <cartella di uscita>
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const OUT = process.argv[2] || '/tmp/bf-measure';
fs.mkdirSync(OUT, { recursive: true });
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new','--remote-debugging-port=9333','--user-data-dir='+fs.mkdtempSync('/tmp/bf-prof-'),'--use-angle=metal','--enable-gpu','--hide-scrollbars','--no-first-run',
  // blocca iubenda: niente banner nei render
  '--host-resolver-rules=MAP *.iubenda.com 127.0.0.1:1','about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let tab; for (let i = 0; i < 50 && !tab; i++) { await sleep(200); try { tab = (await (await fetch('http://127.0.0.1:9333/json/list')).json()).find(t => t.type === 'page'); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const wait = new Map(); const net = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) return wait.get(m.id)?.(m);
  if (m.method === 'Network.responseReceived') net.set(m.params.requestId, { url: m.params.response.url, n: 0 });
  if (m.method === 'Network.loadingFinished' && net.has(m.params.requestId)) net.get(m.params.requestId).n = m.params.encodedDataLength;
  if (m.method === 'Runtime.exceptionThrown') console.log('ERR', m.params.exceptionDetails.text); };
const cdp = (method, params = {}) => new Promise(r => { wait.set(++id, m => r(m.result)); ws.send(JSON.stringify({ id, method, params })); });
const ev = async x => (await cdp('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result.value;
await cdp('Page.enable'); await cdp('Network.enable'); await cdp('Runtime.enable');
await cdp('Page.addScriptToEvaluateOnNewDocument', { source: `window.__s={calls:0,tris:0};for(const n of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']){const P=WebGL2RenderingContext.prototype,f=P[n];P[n]=function(mode,...a){const cnt=n.startsWith('drawElements')?a[0]:a[1];__s.calls++;if(mode===4)__s.tris+=cnt/3;return f.call(this,mode,...a)}}` });
async function open(w, h, dpr, mobile) { await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: dpr, mobile });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: mobile });
  await cdp('Page.navigate', { url: 'http://127.0.0.1:8000/?realismo=' + PILOT }); for (let i = 0; i < 100; i++) { await sleep(200); if (await ev('!!window.galleryView && !document.getElementById("load")' + (PILOT ? ' && !!window.' + (B ? 'basementReady' : 'realismReady') : ''))) break; }
  await ev(`document.querySelectorAll('body > *:not(#c)').forEach(e=>e.style.visibility='hidden')`); await sleep(3500); }
const go = v => ev(`Object.assign(window.galleryView, ${JSON.stringify(v)})`);
const shot = async name => { await sleep(500); const r = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 85 }); fs.writeFileSync(`${OUT}/${name}.jpg`, Buffer.from(r.data, 'base64')); };
const stats = () => ev(`new Promise(res=>{requestAnimationFrame(()=>{__s.calls=0;__s.tris=0;let n=0,t0=performance.now();const f=()=>{n++; if(performance.now()-t0<3000) requestAnimationFrame(f); else res({fps:+(n/(performance.now()-t0)*1000).toFixed(1),calls:Math.round(__s.calls/n),tris:Math.round(__s.tris/n)})};requestAnimationFrame(f)})})`);
// FLOOR=b node tools/realism/measure.mjs … → viste del piano interrato
const B = process.env.FLOOR === 'b';
const views = B ? {
  scala:    { x: 50.6, z: 3.6, yaw: 1.45, pitch: -.02 },    // dalla scala verso la sala (IMG_8740)
  arco:     { x: 49.6, z: 2.6, yaw: 1.75, pitch: .06 },     // pannelli e arco (IMG_8729)
  rossi:    { x: 49.3, z: 5.2, yaw: .95, pitch: .04 },      // pannelli rossi (IMG_8737)
  pilastro: { x: 43.6, z: 2.2, yaw: 2.3, pitch: 0 },        // pilastro ovest e plinto (IMG_8731)
  ovest:    { x: 44.4, z: 3.6, yaw: 1.57, pitch: .06 },     // sala ovest
  muro:     { x: 42.6, z: 3.0, yaw: 0, pitch: .05 },        // muro in pietra da vicino
  gradini:  { x: 49.0, z: 1.9, yaw: -2.4, pitch: -.05 },    // scala e pianerottolo (IMG_8728)
  nordest:  { x: 49.0, z: 4.6, yaw: -.85, pitch: .1 },      // angolo nord-est
} : {
  start:    { x: 2.1, z: .85, yaw: -1.85, pitch: -.04 },    // prima inquadratura del sito
  ingresso: { x: 3.2, z: 3.2, yaw: .2, pitch: .02 },        // parete nord d'ingresso (IMG_8703)
  vetrine:  { x: 4.6, z: 4.4, yaw: 1.62, pitch: .02 },      // vetrine e bancone (IMG_8717)
  setto:    { x: 7.3, z: 5.4, yaw: -1.57, pitch: .08 },     // setto con le nicchie (IMG_8719)
  sala:     { x: 7.8, z: 3.6, yaw: 3.0, pitch: .04 },       // parete sud (IMG_8715)
  fondo:    { x: 12.6, z: 1.9, yaw: -1.68, pitch: .04 },    // lunetta di fondo (IMG_8707)
  pietre:   { x: 13.9, z: 1.2, yaw: 3.14, pitch: .06 },     // parete delle Pietre (IMG_8742)
  nord:     { x: 13.3, z: 3.3, yaw: .12, pitch: .08 },      // parete nord sotto la volta (IMG_8710)
};
let PILOT = 0;
await open(900, 1200, 1, false); await sleep(4000);   // giro a vuoto: scalda la cache, altrimenti le prime opere escono nere
for (PILOT of [0, 1]) {
  const tag = PILOT ? 'dopo' : 'prima';
  await cdp('Emulation.setCPUThrottlingRate', { rate: 1 }); await open(900, 1200, 1, false);
  for (const [n, v] of Object.entries(views)) { await go(v); await shot(tag + '-' + n); console.log(tag, n, JSON.stringify(await stats())); }
  for (const [label, w, h, dpr, mob] of [['desktop 1440x900 @2x', 1440, 900, 2, false], ['mobile 390x844 @3x', 390, 844, 3, true]]) {
    await cdp('Emulation.setCPUThrottlingRate', { rate: 1 }); await open(w, h, dpr, mob); await go(B ? views.scala : views.fondo);
    for (const rate of [1, 4]) { await cdp('Emulation.setCPUThrottlingRate', { rate }); console.log(tag, label, 'cpu x' + rate, JSON.stringify(await stats())); } }
}
const seen = new Map(); for (const r of net.values()) if (/assets\/realism|GLTFLoader|BufferGeometryUtils/.test(r.url)) seen.set(r.url.split('/').pop(), r.n);
console.log('rete realismo', JSON.stringify(Object.fromEntries(seen)));
ws.close(); chrome.kill();
