// Renders scene.html into the home page's header video, one frame at a time, through headless Chrome.
//
//   node tools/header_video/render.mjs                 # full render → assets/header.{mp4,webm}, header_poster.webp
//   node tools/header_video/render.mjs --stills 2.8,6  # just PNGs of those moments, for checking a change
//
// Frames are captured by calling the scene's render(t) and screenshotting, never by recording real time,
// so a slow machine can't drop frames. Needs Google Chrome; the encode step needs ffmpeg (brew install ffmpeg).
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '../..');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const FPS = 30;
const POINTS = { width: 393, height: 854 };
const SCALE = 680 / 393;                       // → 680×1478, the size of the app screenshots in assets/

const args = process.argv.slice(2);
const stillsArg = args.includes('--stills') ? args[args.indexOf('--stills') + 1] : null;
const outDir = args.includes('--out') ? resolve(args[args.indexOf('--out') + 1]) : mkdtempSync(join(tmpdir(), 'header-video-'));

const profile = mkdtempSync(join(tmpdir(), 'header-video-chrome-'));
const chrome = spawn(CHROME, [
  '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
  '--allow-file-access-from-files', '--hide-scrollbars', '--force-color-profile=srgb', 'about:blank',
], { stdio: 'ignore' });

try {
  const port = await waitForPort();
  const { webSocketDebuggerUrl } = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json())
    .find(t => t.type === 'page');
  const cdp = await connect(webSocketDebuggerUrl);

  await cdp('Emulation.setDeviceMetricsOverride', { ...POINTS, deviceScaleFactor: SCALE, mobile: false });
  await cdp('Page.enable');
  await cdp('Page.navigate', { url: pathToFileURL(join(HERE, 'scene.html')).href + '?capture' });
  await evaluate(cdp, `new Promise(r => document.readyState === 'complete' ? r() : addEventListener('load', r))`);
  await evaluate(cdp, 'window.sceneReady');
  const duration = await evaluate(cdp, 'window.DURATION');

  const times = stillsArg
    ? stillsArg.split(',').map(Number)
    : Array.from({ length: Math.round(duration * FPS) }, (_, i) => i / FPS);

  mkdirSync(outDir, { recursive: true });
  for (const [i, t] of times.entries()) {
    await evaluate(cdp, `render(${t})`);
    const { data } = await cdp('Page.captureScreenshot', { format: 'png' });
    const name = stillsArg ? `still_${t.toFixed(2)}.png` : `${String(i).padStart(4, '0')}.png`;
    writeFileSync(join(outDir, name), Buffer.from(data, 'base64'));
    if (!stillsArg && i % 60 === 0) console.log(`frame ${i}/${times.length}`);
  }
  console.log(`${times.length} frame(s) in ${outDir}`);

  if (!stillsArg) encode(outDir);
} finally {
  const exited = new Promise(r => chrome.once('exit', r));
  chrome.kill();
  await exited;
  rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
}

function encode(frames) {
  const ffmpeg = ['/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg'].find(existsSync);
  if (!ffmpeg) throw new Error('ffmpeg not found — brew install ffmpeg, then rerun');
  const input = ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(frames, '%04d.png')];
  const assets = join(ROOT, 'assets');
  execFileSync(ffmpeg, [...input, '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart', '-an', join(assets, 'header.mp4')], { stdio: 'inherit' });
  execFileSync(ffmpeg, [...input, '-c:v', 'libvpx-vp9', '-crf', '36', '-b:v', '0', '-row-mt', '1',
    '-pix_fmt', 'yuv420p', '-an', join(assets, 'header.webm')], { stdio: 'inherit' });
  // Homebrew's ffmpeg ships without a WebP encoder, so the poster goes through cwebp (brew install webp).
  const cwebp = ['/opt/homebrew/bin/cwebp', '/usr/local/bin/cwebp'].find(existsSync);
  if (!cwebp) throw new Error('cwebp not found — brew install webp, then rerun');
  execFileSync(cwebp, ['-quiet', '-q', '82', join(frames, '0000.png'), '-o', join(assets, 'header_poster.webp')], { stdio: 'inherit' });
  console.log('wrote assets/header.mp4, assets/header.webm, assets/header_poster.webp');
}

async function waitForPort() {
  const file = join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 100; i++) {
    if (existsSync(file)) { const port = readFileSync(file, 'utf8').split('\n')[0]; if (port) return port; }
    await new Promise(r => setTimeout(r, 100));
  }
  throw new Error('Chrome did not start');
}

function connect(url) {
  const ws = new WebSocket(url);
  let id = 0;
  const pending = new Map();
  ws.onmessage = ({ data }) => {
    const msg = JSON.parse(data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result);
    }
  };
  return new Promise((ready, fail) => {
    ws.onerror = fail;
    ws.onopen = () => ready((method, params = {}) => new Promise((resolve, reject) => {
      pending.set(++id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    }));
  });
}

async function evaluate(cdp, expression) {
  const { result, exceptionDetails } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
  return result.value;
}
