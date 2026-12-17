/* =========================================================
   VERIFIKASI VISUAL: potret beberapa detik kunci, bukan render penuh.

   AI tidak bisa menonton video — ia hanya bisa MELIHAT frame. Skrip ini
   membekukan timeline di detik yang diminta (OPENER.seek), menunggu browser
   selesai menggambar, lalu memotret. 6–20 frame sudah cukup untuk menilai
   satu explainer; JANGAN merender semua frame hanya untuk mengecek
   (60 dtk × 60 fps = 3.600 gambar — itu kerja export-frames.mjs, dan hanya
   bila user minta MP4).

   Berjalan otomatis memakai:
     1) puppeteer (bila terpasang), ATAU
     2) Chrome / Edge lokal lewat Chrome DevTools Protocol (CDP) bawaan Node 22+
        TANPA perlu `npm install puppeteer`!

   Pakai (dari folder proyek, tanpa server; berkas dibuka lewat file://):
     node <path>/snap.mjs shots 1 3.5 8 12 20
     URL="file:///C:/proyek/index.html?clean=1" node <path>/snap.mjs shots 1 3.5 8
   ========================================================= */
import { pathToFileURL } from 'node:url';
import { mkdir, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { join } from 'node:path';
import { tmpdir } from 'node:os';

const [outDir, ...times] = process.argv.slice(2);
if (!outDir || !times.length) {
  console.log('pakai: node snap.mjs <folder-output> <detik> [<detik> ...]');
  process.exit(1);
}
const URL = process.env.URL || pathToFileURL(process.cwd()).href + '/index.html?clean=1';
await mkdir(outDir, { recursive: true });

function findBrowser() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium-browser',
    '/usr/bin/chromium'
  ].filter(Boolean);
  return candidates.find(p => existsSync(p));
}

async function runWithCDP() {
  const exe = findBrowser();
  if (!exe) throw new Error('Chrome/Edge tidak ditemukan dan puppeteer belum terpasang.');
  const port = 9222 + Math.floor(Math.random() * 500);
  const profileDir = join(tmpdir(), 'bang-motion-cdp-' + Date.now());
  const proc = spawn(exe, [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--enable-gpu',
    '--use-gl=angle',
    '--enable-webgl',
    '--ignore-gpu-blocklist',
    '--autoplay-policy=no-user-gesture-required',
    '--allow-file-access-from-files',
    'about:blank'
  ], { stdio: 'ignore' });

  let targets = null;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      targets = await r.json();
      if (targets && targets.length) break;
    } catch {}
    await new Promise(r => setTimeout(r, 150));
  }
  const pageTarget = targets.find(t => t.type === 'page') || targets[0];
  const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let seq = 1;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = seq++;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression, awaitPromise = true) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
    return r.result ? r.result.value : undefined;
  };

  try {
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Page.navigate', { url: URL });
    for (let i = 0; i < 120; i++) {
      const ok = await evaluate('Boolean(window.OPENER && window.OPENER.ready && (!window.OPENER.clipsReady || window.OPENER.clipsReady()))', false).catch(() => false);
      if (ok) break;
      await new Promise(r => setTimeout(r, 200));
    }
    const { W, H } = await evaluate('({ W: window.OPENER.W || 1920, H: window.OPENER.H || 1080 })', false);
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    // Tunggu sebentar agar fit() pada resize selesai dan set stage penuh ke 1:1
    await evaluate(`document.querySelector('#stage').style.transform = 'translate(-50%,-50%) scale(1)';`, false);

    for (const ts of times) {
      const t = Number(ts);
      await evaluate(`(async () => {
        const time = ${t};
        if (window.OPENER.seekFrame) { await window.OPENER.seekFrame(time); window.OPENER.seek(time); }
        else {
          window.OPENER.seek(time);
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          window.OPENER.seek(time);
        }
      })()`, true);
      const shot = await send('Page.captureScreenshot', {
        format: 'png',
        clip: { x: 0, y: 0, width: W, height: H, scale: 1 }
      });
      await writeFile(`${outDir}/t${t.toFixed(2).replace('.', '_')}.png`, Buffer.from(shot.data, 'base64'));
      process.stdout.write(`${t} `);
    }
    console.log('\nselesai');
  } finally {
    try { ws.close(); } catch {}
    try { proc.kill(); } catch {}
  }
}

await runWithCDP();
