/* =========================================================
   Render HTML Bang Motion (index.html) frame-by-frame ke MP4
   memakai Chrome/Edge Headless (CDP) + FFmpeg.

   Keunggulan:
   - 100% piksel browser asli: Google Fonts (Bricolage Grotesque, Caveat,
     IBM Plex Mono), SVG directional motion blur, garis anotasi SVG, dan
     CSS drop-shadow tampil persis seperti di layar.
   - Tanpa perlu `npm install puppeteer` (menggunakan Chrome/Edge lokal
     lewat WebSocket CDP bawaan Node 22+).
   - Mendukung paralelisasi multi-tab (WORKERS=4) dan langsung menggabungkan
     audio Voice-Over (`#vo` / AUDIO=...) ke MP4 H.264 (yuv420p, +faststart).

   Pakai:
     node scripts/export-frames.mjs [index.html] [output.mp4]
     FPS=30 WORKERS=4 node scripts/export-frames.mjs explainer-gunung-berapi/index.html explainer-gunung-berapi/video.mp4
   ========================================================= */
import { pathToFileURL } from 'node:url';
import { mkdir, rm, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { tmpdir } from 'node:os';

const inputHtml = resolve(process.argv[2] || 'index.html');
const outputMp4 = resolve(process.argv[3] || join(dirname(inputHtml), 'output.mp4'));
const FPS = Number(process.env.FPS || 30);
const WORKERS = Number(process.env.WORKERS || 4);
const URL = process.env.URL || `${pathToFileURL(inputHtml).href}?clean=1`;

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

async function connectTab(port, targetId) {
  const r = await fetch(`http://127.0.0.1:${port}/json/list`);
  const list = await r.json();
  const target = targetId ? list.find(t => t.id === targetId) : (list.find(t => t.type === 'page') || list[0]);
  const ws = new WebSocket(target.webSocketDebuggerUrl);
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
    const to = setTimeout(() => { pending.delete(id); rej(new Error(`CDP timeout: ${method}`)); }, 15000);
    pending.set(id, { res: v => { clearTimeout(to); res(v); }, rej: e => { clearTimeout(to); rej(e); } });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression, awaitPromise = true) => {
    const res = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise });
    if (res.exceptionDetails) throw new Error(res.exceptionDetails.text);
    return res.result ? res.result.value : undefined;
  };
  return { ws, send, evaluate };
}

async function initPage(tab, W, H) {
  await tab.send('Page.enable');
  await tab.send('Runtime.enable');
  await tab.send('Page.navigate', { url: URL });
  for (let i = 0; i < 150; i++) {
    const ok = await tab.evaluate('Boolean(window.OPENER && window.OPENER.ready && (!window.OPENER.clipsReady || window.OPENER.clipsReady()))', false).catch(() => false);
    if (ok) break;
    await new Promise(r => setTimeout(r, 200));
  }
  await tab.evaluate('document.fonts.ready', true);
  if (W && H) {
    await tab.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await tab.evaluate(`document.querySelector('#stage').style.transform = 'translate(-50%,-50%) scale(1)';`, false);
  }
}

const exe = findBrowser();
if (!exe) throw new Error('Chrome/Edge tidak ditemukan.');

const port = 9300 + Math.floor(Math.random() * 500);
const profileDir = join(tmpdir(), 'bang-motion-export-' + Date.now());
const framesDir = join(tmpdir(), 'bang-motion-frames-' + Date.now());
await mkdir(framesDir, { recursive: true });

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

for (let i = 0; i < 60; i++) {
  try {
    const r = await fetch(`http://127.0.0.1:${port}/json/list`);
    const t = await r.json();
    if (t && t.length) break;
  } catch {}
  await new Promise(r => setTimeout(r, 150));
}

try {
  // Inisialisasi tab pertama untuk membaca W, H, DURATION, dan audio src
  const firstTab = await connectTab(port);
  await initPage(firstTab);
  const meta = await firstTab.evaluate(`(() => {
    const voEl = document.querySelector('#vo');
    return {
      W: window.OPENER.W || 1920,
      H: window.OPENER.H || 1080,
      DURATION: window.OPENER.DURATION || 10,
      voSrc: voEl ? voEl.getAttribute('src') : ''
    };
  })()`, false);

  const { W, H, DURATION, voSrc } = meta;
  await firstTab.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await firstTab.evaluate(`document.querySelector('#stage').style.transform = 'translate(-50%,-50%) scale(1)';`, false);

  const totalFrames = Math.ceil(DURATION * FPS);
  console.log(`Merender ${totalFrames} frame @ ${FPS} fps (${DURATION}s, ${W}x${H}) memakai ${WORKERS} tab Chrome paralel...`);

  const tabs = [firstTab];
  for (let w = 1; w < WORKERS; w++) {
    const { targetId } = await firstTab.send('Target.createTarget', { url: 'about:blank' });
    const tab = await connectTab(port, targetId);
    await initPage(tab, W, H);
    tabs.push(tab);
  }

  let nextFrame = 0;
  let doneFrames = 0;
  const t0 = Date.now();

  await Promise.all(tabs.map(async (tab) => {
    while (true) {
      const i = nextFrame++;
      if (i >= totalFrames) break;
      const t = i / FPS;
      await tab.evaluate(`(async () => {
        const time = ${t};
        if (window.OPENER.seekFrame) { await window.OPENER.seekFrame(time); window.OPENER.seek(time); }
        else {
          window.OPENER.seek(time);
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          window.OPENER.seek(time);
        }
      })()`, true);
      const shot = await tab.send('Page.captureScreenshot', {
        format: 'jpeg',
        quality: 96,
        clip: { x: 0, y: 0, width: W, height: H, scale: 1 },
        optimizeForSpeed: true
      });
      await writeFile(join(framesDir, `f${String(i).padStart(5, '0')}.jpg`), Buffer.from(shot.data, 'base64'));
      doneFrames++;
      if (doneFrames % FPS === 0 || doneFrames === totalFrames) {
        const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
        process.stdout.write(`\r${doneFrames}/${totalFrames} frame (${(doneFrames / totalFrames * 100).toFixed(0)}%) · ${elapsed}s`);
      }
    }
  }));

  console.log('\nMenggabungkan frame + audio dengan FFmpeg...');
  const audioPath = process.env.AUDIO || (voSrc ? resolve(dirname(inputHtml), voSrc) : '');
  const ffArgs = [
    '-y',
    '-framerate', String(FPS),
    '-i', join(framesDir, 'f%05d.jpg')
  ];
  if (audioPath && existsSync(audioPath)) {
    ffArgs.push('-i', audioPath, '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'aac', '-b:a', '192k', '-shortest');
  }
  ffArgs.push(
    '-c:v', 'libx264',
    '-preset', 'fast',
    '-crf', '18',
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart',
    outputMp4
  );

  await new Promise((res, rej) => {
    const ff = spawn('ffmpeg', ffArgs, { stdio: 'inherit' });
    ff.on('exit', code => code === 0 ? res() : rej(new Error(`ffmpeg exited with code ${code}`)));
  });

  console.log(`Selesai -> ${outputMp4}`);
  for (const tab of tabs) { try { tab.ws.close(); } catch {} }
} finally {
  try { proc.kill(); } catch {}
  try { await rm(framesDir, { recursive: true, force: true }); } catch {}
}
