/* =========================================================
   narra-motion · export-events.mjs
   Membaca event suara dari timeline (window.EV, diisi helper cue() di starter)
   + durasi (window.OPENER.DURATION) lewat Chrome/Edge headless (CDP, file://,
   tanpa npm install), lalu menulis sound/events.json untuk sound/mix.py.

   Pakai:
     node scripts/export-events.mjs <proyek>/index.html [<proyek>/sound/events.json]
   Hasil: {"dur": 32.5, "ev": [{"t": 1.2, "type": "whoosh", "gain": .7, "pan": -.3}, ...]}
   ========================================================= */
import { pathToFileURL } from 'node:url';
import { mkdir, writeFile, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { tmpdir } from 'node:os';

const inputHtml = resolve(process.argv[2] || 'index.html');
const outJson = resolve(process.argv[3] || join(dirname(inputHtml), 'sound', 'events.json'));
if (!existsSync(inputHtml)) { console.error('index.html tidak ditemukan: ' + inputHtml); process.exit(2); }

const exe = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium-browser', '/usr/bin/chromium'
].filter(Boolean).find(p => existsSync(p));
if (!exe) { console.error('Chrome/Edge tidak ditemukan (set CHROME_PATH).'); process.exit(1); }

const port = 9800 + Math.floor(Math.random() * 150);
const profile = join(tmpdir(), 'narra-events-' + process.pid);
const proc = spawn(exe, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });

const sleep = ms => new Promise(r => setTimeout(r, ms));
let code = 0;
try {
  let list = [];
  for (let i = 0; i < 80 && !list.length; i++) { try { list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch {} if (!list.length) await sleep(150); }
  const target = list.find(t => t.type === 'page') || list[0];
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let seq = 1; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); } };
  const send = (method, params = {}) => new Promise((res, rej) => { const id = seq++; pend.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
  const ev = async x => { const r = await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text); return r.result?.value; };

  await send('Page.enable'); await send('Runtime.enable');
  await send('Page.navigate', { url: pathToFileURL(inputHtml).href + '?clean=1' });
  let ok = false;
  for (let i = 0; i < 150 && !ok; i++) { ok = await ev('Boolean(window.OPENER && window.OPENER.ready)').catch(() => false); if (!ok) await sleep(200); }
  if (!ok) throw new Error('window.OPENER.ready tidak pernah true (font/CDN gagal termuat?)');
  const data = await ev(`(() => ({ dur: window.OPENER.DURATION, ev: (window.EV || []).slice().sort((a, b) => a.t - b.t) }))()`);
  const bad = data.ev.filter(e => !(e.t >= 0 && e.t <= data.dur + 0.5) || typeof e.type !== 'string');
  if (bad.length) console.warn(`PERINGATAN: ${bad.length} event di luar durasi / tanpa jenis:`, bad.slice(0, 5));
  await mkdir(dirname(outJson), { recursive: true });
  await writeFile(outJson, JSON.stringify(data, null, 1));
  const types = {}; for (const e of data.ev) types[e.type] = (types[e.type] || 0) + 1;
  console.log(`events ${data.ev.length} · dur ${data.dur}s → ${outJson}`);
  console.log('per jenis:', JSON.stringify(types));
  if (!data.ev.length) console.warn('PERINGATAN: belum ada cue(). Setiap aksi yang terlihat butuh suara (references/sound.md §2).');
  ws.close();
} catch (e) { console.error(e.message); code = 1; }
finally { try { proc.kill(); } catch {} await sleep(300); try { await rm(profile, { recursive: true, force: true }); } catch {} }
process.exit(code);
