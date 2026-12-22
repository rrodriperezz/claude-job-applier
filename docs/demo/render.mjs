// Exports demo.html to docs/demo.gif, docs/demo.mp4 and docs/demo-still.png.
//
//   node docs/demo/render.mjs            # everything
//   node docs/demo/render.mjs 5.5 11.2   # only PNGs of those seconds, in out/demo/
//
// Needs Node 22 or newer, ffmpeg on the PATH and Chrome (set CHROME to its path if it
// is not found). No npm packages: it talks to Chrome over the DevTools protocol.

import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const DOCS = dirname(HERE);
const WORK = join(dirname(DOCS), 'out', 'demo');
const FPS = 20;
const SIZE = { width: 840, height: 528, deviceScaleFactor: 1.5, mobile: false };

const chrome = [
  process.env.CHROME,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
].find((p) => p && existsSync(p));
if (!chrome) throw new Error('Chrome not found: set CHROME to its path');

const profile = mkdtempSync(join(tmpdir(), 'demo-chrome-'));
const browser = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', '--hide-scrollbars',
  '--no-first-run', `--user-data-dir=${profile}`, 'about:blank']);

const port = await new Promise((resolve, reject) => {
  let log = '';
  browser.stderr.on('data', (d) => {
    log += d;
    const m = log.match(/ws:\/\/127\.0\.0\.1:(\d+)\//);
    if (m) resolve(m[1]);
  });
  browser.on('exit', () => reject(new Error(`Chrome closed early:\n${log}`)));
});

const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const ws = new WebSocket(pages.find((p) => p.type === 'page').webSocketDebuggerUrl);
await new Promise((r) => { ws.onopen = r; });
let id = 0;
const waiting = new Map();
const listeners = new Map();
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  if (m.id) {
    const { resolve, reject } = waiting.get(m.id);
    waiting.delete(m.id);
    m.error ? reject(new Error(m.error.message)) : resolve(m.result);
  } else listeners.get(m.method)?.(m.params);
};
const send = (method, params = {}) => new Promise((resolve, reject) => {
  waiting.set(++id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description);
  return r.result.value;
};
const shot = async (t, file) => {
  await evaluate(`seek(${t})`);
  const { data } = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(file, Buffer.from(data, 'base64'));
};

try {
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', SIZE);
  const loaded = new Promise((r) => listeners.set('Page.loadEventFired', r));
  await send('Page.navigate', { url: `${pathToFileURL(join(HERE, 'demo.html'))}#render` });
  await loaded;
  await evaluate('document.fonts.ready.then(() => true)');

  rmSync(WORK, { recursive: true, force: true });
  mkdirSync(WORK, { recursive: true });
  const wanted = process.argv.slice(2).map(Number);
  if (wanted.length) {
    for (const t of wanted) await shot(t, join(WORK, `at-${t}.png`));
    console.log(`PNGs in ${WORK}`);
  } else {
    const duration = await evaluate('DURATION');
    const total = Math.round(duration * FPS);
    for (let i = 0; i < total; i++) await shot(i / FPS, join(WORK, `f${String(i).padStart(4, '0')}.png`));
    await shot(duration, join(DOCS, 'demo-still.png'));

    const ffmpeg = (...args) => {
      const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(WORK, 'f%04d.png'), ...args]);
      if (r.status !== 0) throw new Error(String(r.stderr || r.error));
    };
    ffmpeg('-filter_complex', 'split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
      join(DOCS, 'demo.gif'));
    ffmpeg('-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', join(DOCS, 'demo.mp4'));
    rmSync(WORK, { recursive: true, force: true });
    for (const f of ['demo.gif', 'demo.mp4', 'demo-still.png']) {
      console.log(`${f}: ${(statSync(join(DOCS, f)).size / 1024).toFixed(0)} KB`);
    }
  }
} finally {
  ws.close();
  browser.kill();
  await new Promise((r) => setTimeout(r, 500));
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
}
