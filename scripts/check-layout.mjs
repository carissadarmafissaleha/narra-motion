/* =========================================================
   narra-motion · check-layout.mjs
   Uji mekanis tata letak di setiap adegan lewat Chrome/Edge headless (file://):
     1. Tumpang tindih antar-teks (.name, .line, .hand, .pnote, .doc, .stamp, .stampblk, .numbox, .bars, .credits)
     2. Tumpang tindih teks dengan shape box (.cut, .grid)
     3. Teks/kotak keluar dari batas panggung (oob)
     4. Teks <pre> meluber melewati lebar kartu .doc (scrollWidth > clientWidth)

   Pakai:
     node scripts/check-layout.mjs <proyek>/index.html 10 20.5 31 ...
   ========================================================= */
import { pathToFileURL } from 'node:url';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';

const [htmlArg, ...timeArgs] = process.argv.slice(2);
if (!htmlArg) {
  console.log('pakai: node check-layout.mjs <index.html> [<detik> ...]');
  process.exit(2);
}
const html = resolve(htmlArg);
if (!existsSync(html)) { console.error('tidak ditemukan:', html); process.exit(2); }

const exe = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium-browser', '/usr/bin/chromium'
].filter(Boolean).find(p => existsSync(p));
if (!exe) { console.error('Chrome/Edge tidak ditemukan.'); process.exit(1); }

const port = 9940 + Math.floor(Math.random() * 50);
const profile = join(tmpdir(), 'narra-layout-' + process.pid);
const proc = spawn(exe, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let hadIssue = false;
try {
  let list = [];
  for (let i = 0; i < 60 && !list.length; i++) {
    try { list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch {}
    if (!list.length) await sleep(150);
  }
  const ws = new WebSocket((list.find(t => t.type === 'page') || list[0]).webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let seq = 1; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); } };
  const send = (method, params = {}) => new Promise((res, rej) => { const id = seq++; pend.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
  const ev = async x => { const r = await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text); return r.result?.value; };

  await send('Page.enable'); await send('Runtime.enable');
  await send('Page.navigate', { url: pathToFileURL(html).href + '?clean=1' });
  for (let i = 0; i < 150; i++) { if (await ev('Boolean(window.OPENER&&window.OPENER.ready)').catch(() => false)) break; await sleep(200); }
  const { W, H, DUR } = await ev('({ W: window.OPENER.W || 1920, H: window.OPENER.H || 1080, DUR: window.OPENER.DURATION || 30 })');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await ev("document.querySelector('#stage').style.transform='translate(-50%,-50%) scale(1)';");

  const times = timeArgs.length ? timeArgs.map(Number) : Array.from({ length: Math.max(1, Math.floor(DUR / 10)) }, (_, i) => Number((i * 10 + 6.5).toFixed(2)));
  for (const t of times) {
    const res = await ev(`(() => {
      window.OPENER.seek(${t});
      const textSel = '.name,.line,.hand,.pnote,.doc,.stamp,.stampblk,.numbox,.bars,.credits';
      const shapeSel = '.cut,.grid';
      const grab = (sel, kind) => [...document.querySelectorAll(sel)].map(el => {
        const st = getComputedStyle(el);
        if (parseFloat(st.opacity) < 0.05) return null;
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0 || r.right < 0 || r.left > ${W} || r.bottom < 0 || r.top > ${H}) return null;
        return { id: el.id || el.className, kind, cls: el.className, l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom) };
      }).filter(Boolean);
      const tx = grab(textSel, 'text'), sh = grab(shapeSel, 'shape');
      const all = [...tx, ...sh];
      const overlaps = [];
      for (let i = 0; i < tx.length; i++) {
        for (let j = 0; j < all.length; j++) {
          const a = tx[i], b = all[j];
          if (a === b) continue;
          if ((a.cls.includes('stamp') && b.cls.includes('doc')) || (b.cls.includes('stamp') && a.cls.includes('doc'))) continue;
          if (b.kind === 'text' && a.id > b.id) continue;
          const ox = Math.min(a.r, b.r) - Math.max(a.l, b.l);
          const oy = Math.min(a.b, b.b) - Math.max(a.t, b.t);
          if (ox > 4 && oy > 4) overlaps.push({ text: a.id, with: b.id, ox, oy });
        }
      }
      const oob = tx.filter(v => v.l < 16 || v.r > ${W} - 16 || v.t < 16 || v.b > ${H} - 16);
      const docOverflow = [...document.querySelectorAll('.doc pre')].filter(p => {
        const doc = p.closest('.doc');
        return doc && parseFloat(getComputedStyle(doc).opacity) >= 0.05 && p.scrollWidth > p.clientWidth + 2;
      }).map(p => ({ id: p.closest('.doc').id || 'doc', scrollW: p.scrollWidth, clientW: p.clientWidth }));
      return { t: ${t}, overlaps, oob, docOverflow };
    })()`);
    if (res.overlaps.length || res.oob.length || res.docOverflow.length) hadIssue = true;
    console.log(`t=${t}:`, JSON.stringify(res));
  }
  ws.close();
} finally { try { proc.kill(); } catch {} }
process.exit(hadIssue ? 1 : 0);
