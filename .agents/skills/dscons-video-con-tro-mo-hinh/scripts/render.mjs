#!/usr/bin/env node
// Page renderer with no dependencies: a local static server plus headless Chrome driven over the DevTools protocol.
// A page is renderable when it sets window.READY = true, window.DURATION (seconds) and window.renderFrame(t).
//
//   frames: node render.mjs --root <page folder> --out <frames folder> [--html index.html] [--size 1920x1080] [--fps 30]
//                           [--from 0] [--to <seconds>] [--workers 2] [--format jpeg|png] [--quality 95]
//                           [--chrome <path to chrome.exe>] [--chrome-flags "<extra flags>"]
//   data  : node render.mjs --root <page folder> --data EV --out ev.json     (any window.<NAME> as JSON: EV, TIMELINE, STATS)
//
// Frames are written as 00000.jpg, 00001.jpg ... for t = from + i / fps. Needs Node 22+ (built-in WebSocket) and Chrome or Edge.
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf('--' + name); return i >= 0 ? argv[i + 1] : def; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
if (typeof WebSocket === 'undefined') { console.error('Node 22 or newer is needed (global WebSocket). Installed: ' + process.version); process.exit(2); }

const root = opt('root'), outPath = opt('out');
if (!root || !outPath) { console.error('Usage: see the header of render.mjs (needs --root and --out)'); process.exit(2); }
const html = opt('html', 'index.html'), dataName = opt('data');
const [W, H] = opt('size', '1920x1080').split('x').map(Number);
const FPS = Number(opt('fps', '30')), FROM = Number(opt('from', '0')), WORKERS = Math.max(1, Number(opt('workers', '2')));
const FORMAT = opt('format', 'jpeg') === 'png' ? 'png' : 'jpeg', QUALITY = Number(opt('quality', '95'));

function findChrome() {
  const L = process.env.LOCALAPPDATA;
  const c = [opt('chrome'), process.env.CHROME_PATH,
    'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    L && path.join(L, 'Google/Chrome/Application/chrome.exe'),
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'];
  return c.find((p) => p && fs.existsSync(p));
}
const chromePath = findChrome();
if (!chromePath) { console.error('Chrome or Edge not found. Pass --chrome <path> or set CHROME_PATH.'); process.exit(2); }

// ---- static server: serves only files under --root ----
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.bin': 'application/octet-stream', '.ogg': 'audio/ogg', '.woff2': 'font/woff2' };
const rootAbs = path.resolve(root);
const server = http.createServer((req, res) => {
  let f;
  try { f = path.resolve(rootAbs, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname)); } catch { res.writeHead(400).end(); return; }
  if (f !== rootAbs && !f.startsWith(rootAbs + path.sep)) { res.writeHead(403).end(); return; }
  fs.stat(f, (e, st) => {
    if (e || !st.isFile()) { res.writeHead(404).end(); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(f).toLowerCase()] || 'application/octet-stream', 'Content-Length': st.size, 'Cache-Control': 'no-store' });
    fs.createReadStream(f).pipe(res);
  });
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/${html}?render`;

// ---- Chrome ----
const userDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cursorfilm-'));
const extra = (opt('chrome-flags', '') || '').split(' ').filter(Boolean);
const chrome = spawn(chromePath, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${userDir}`, '--no-first-run', '--no-default-browser-check',
  '--hide-scrollbars', '--mute-audio', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
  '--force-device-scale-factor=1', '--ignore-gpu-blocklist', `--window-size=${W},${H}`, ...extra, 'about:blank'], { stdio: 'ignore' });
let ws, cleaned = false;
async function cleanup() {
  if (cleaned) return; cleaned = true;
  try { ws?.close(); } catch {}
  chrome.kill(); server.close();
  await sleep(500);
  if (userDir.startsWith(os.tmpdir())) { try { fs.rmSync(userDir, { recursive: true, force: true }); } catch {} }
}
process.on('SIGINT', async () => { await cleanup(); process.exit(130); });

try {
  let wsUrl;
  for (let i = 0; i < 150 && !wsUrl; i++) {
    try { const [port, p] = fs.readFileSync(path.join(userDir, 'DevToolsActivePort'), 'utf8').trim().split('\n'); wsUrl = `ws://127.0.0.1:${port}${p}`; } catch { await sleep(200); }
  }
  if (!wsUrl) throw new Error('Chrome did not start (no DevTools port after 30 s)');
  ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.addEventListener('open', res); ws.addEventListener('error', () => rej(new Error('DevTools connection failed'))); });
  let nid = 0; const pending = new Map(), pageErrors = [];
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const { res, rej } = pending.get(m.id); pending.delete(m.id); m.error ? rej(new Error(m.error.message)) : res(m.result); }
    else if (m.method === 'Runtime.exceptionThrown') pageErrors.push(m.params.exceptionDetails?.exception?.description || m.params.exceptionDetails?.text);
    else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') pageErrors.push(m.params.args.map((a) => a.value ?? a.description).join(' '));
  });
  // every command has a deadline: a browser that never answers must not hang the whole render
  const TIMEOUT = Number(opt('timeout', '90')) * 1000;
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => {
    const id = ++nid;
    const timer = setTimeout(() => { pending.delete(id); rej(new Error(`${method} did not answer in ${TIMEOUT / 1000} s`)); }, TIMEOUT);
    pending.set(id, { res: (v) => { clearTimeout(timer); res(v); }, rej: (e) => { clearTimeout(timer); rej(e); } });
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });

  async function openPage() {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank' });   // the size comes from setDeviceMetricsOverride
    const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
    const s = (m, p) => send(m, p, sessionId);
    await s('Page.enable'); await s('Runtime.enable');
    await s('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await s('Emulation.setFocusEmulationEnabled', { enabled: true });
    await s('Page.navigate', { url });
    const t0 = Date.now();
    for (;;) {
      let ok = false;
      try { ok = (await s('Runtime.evaluate', { expression: 'window.READY === true', returnByValue: true })).result.value === true; } catch {}
      if (ok) break;
      if (pageErrors.length) throw new Error('page error: ' + pageErrors[0]);
      if (Date.now() - t0 > 180000) throw new Error('page not ready after 180 s (does it set window.READY?)');
      await sleep(300);
    }
    return s;
  }
  const value = async (s, expression) => {
    const r = await s('Runtime.evaluate', { expression, returnByValue: true });
    if (r.exceptionDetails) throw new Error('page error: ' + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
    return r.result.value;
  };

  if (dataName) {                                       // ---- data mode ----
    const s = await openPage();
    const json = await value(s, `JSON.stringify(window[${JSON.stringify(dataName)}])`);
    if (json === undefined) throw new Error(`window.${dataName} is not defined`);
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, json);
    console.log(`window.${dataName} -> ${outPath} (${json.length} characters)`);
  } else {                                              // ---- frames mode ----
    const probe = await openPage();
    const duration = Number(await value(probe, 'window.DURATION'));
    const to = Number(opt('to', String(duration)));
    if (!(to > FROM)) throw new Error(`nothing to render: from ${FROM} to ${to} (page duration ${duration})`);
    const total = Math.round((to - FROM) * FPS);
    fs.mkdirSync(outPath, { recursive: true });
    const sessions = [probe];
    for (let w = 1; w < WORKERS; w++) sessions.push(await openPage());
    const t0 = Date.now(); let done = 0;
    await Promise.all(sessions.map(async (s, w) => {
      for (let i = w; i < total; i += WORKERS) {
        let shot;
        for (let attempt = 1; !shot; attempt++) {         // a frame that stalls is drawn and captured again, up to 3 times
          try {
            await value(s, `window.renderFrame(${FROM + i / FPS})`);
            shot = await s('Page.captureScreenshot', { format: FORMAT, ...(FORMAT === 'jpeg' ? { quality: QUALITY } : {}), fromSurface: true });
          } catch (e) {
            if (attempt >= 3) throw new Error(`frame ${i} (t = ${(FROM + i / FPS).toFixed(3)} s) failed 3 times: ${e.message}`);
            console.error(`frame ${i}: ${e.message}; trying again (${attempt}/3)`);
            try { await s('Page.bringToFront'); } catch {}
            await sleep(500);
          }
        }
        fs.writeFileSync(path.join(outPath, String(i).padStart(5, '0') + (FORMAT === 'jpeg' ? '.jpg' : '.png')), Buffer.from(shot.data, 'base64'));
        done++;
        if (done % 30 === 0 || done === total) {
          const el = (Date.now() - t0) / 1000;
          console.log(`frame ${done}/${total}  ${el.toFixed(0)} s  eta ${((total - done) * el / done).toFixed(0)} s`);
        }
      }
    }));
    console.log(`${total} frames, ${W}x${H}, ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${outPath}`);
  }
  if (pageErrors.length) console.error('page reported errors:\n' + [...new Set(pageErrors)].slice(0, 5).join('\n'));
} catch (e) {
  console.error('render failed: ' + e.message);
  process.exitCode = 1;
} finally {
  await cleanup();
}
process.exit(process.exitCode || 0);
