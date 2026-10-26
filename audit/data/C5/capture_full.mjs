// Full-page capture for C5. qa/capture.mjs (C1, read-only here) shoots only the first viewport, which for settings
// leaves the ingest status and data sections below the fold. This copy keeps its CDP session and fault handling
// and adds captureBeyondViewport, so each PNG is viewport-wide and as tall as the whole screen.
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const shared = await import(resolve(here, '../../../mvp/meta-ai-v0/impl/swipe-ui/qa/capture.mjs'));
const { faultUrl } = shared;

const FAULTS = { empty: 'empty', error: '500' };
const VIEWPORTS = { '390x844': { width: 390, height: 844 }, '1280x800': { width: 1280, height: 800 } };

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function launchChrome(profile) {
  const chrome = spawn(process.env.CHROME || 'google-chrome', [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--remote-debugging-port=0',
    `--user-data-dir=${profile}`, 'about:blank',
  ], { stdio: 'ignore' });
  const portFile = `${profile}/DevToolsActivePort`;
  for (let i = 0; i < 100; i += 1) {
    if (existsSync(portFile)) {
      const port = readFileSync(portFile, 'utf8').split('\n')[0];
      try {
        const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
        const page = list.find((t) => t.type === 'page');
        if (page) return { chrome, wsUrl: page.webSocketDebuggerUrl };
      } catch {}
    }
    await sleep(100);
  }
  chrome.kill('SIGKILL');
  throw new Error('chrome did not start');
}

async function waitSettled(inflight, evaluate) {
  let quietSince = Date.now();
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    if (inflight.size > 0) quietSince = Date.now();
    const loading = await evaluate(() => document.querySelector('[data-state="loading"]') !== null || document.readyState !== 'complete');
    if (loading) quietSince = Date.now();
    if (Date.now() - quietSince >= 600) return;
    await sleep(100);
  }
  throw new Error('page did not settle within 20s');
}

async function captureFull(args) {
  const viewport = VIEWPORTS[args.viewport];
  const profile = mkdtempSync(`${tmpdir()}/capture-chrome-`);
  const { chrome, wsUrl } = await launchChrome(profile);
  try {
    const ws = new WebSocket(wsUrl);
    await new Promise((r) => ws.addEventListener('open', r, { once: true }));
    let nextId = 0;
    const pending = new Map();
    const inflight = new Set();
    let send;
    ws.addEventListener('message', (e) => {
      const msg = JSON.parse(e.data);
      if (msg.id !== undefined && pending.has(msg.id)) {
        pending.get(msg.id)(msg);
        pending.delete(msg.id);
      } else if (msg.method === 'Fetch.requestPaused') {
        const { requestId, request } = msg.params;
        send('Fetch.continueRequest', { requestId, url: faultUrl(request.url, args.state) });
      } else if (msg.method === 'Network.requestWillBeSent') {
        inflight.add(msg.params.requestId);
      } else if (msg.method === 'Network.loadingFinished' || msg.method === 'Network.loadingFailed') {
        inflight.delete(msg.params.requestId);
      }
    });
    send = (method, params = {}) => new Promise((resolveSend, reject) => {
      const id = ++nextId;
      pending.set(id, (msg) => (msg.error ? reject(new Error(`${method}: ${msg.error.message}`)) : resolveSend(msg.result)));
      ws.send(JSON.stringify({ id, method, params }));
    });
    const evaluate = async (fn) => (await send('Runtime.evaluate', { expression: `(${fn})()`, returnByValue: true, awaitPromise: true })).result.value;

    await send('Page.enable');
    await send('Network.enable');
    await send('Emulation.setDeviceMetricsOverride', {
      width: viewport.width, height: viewport.height, deviceScaleFactor: 1, mobile: viewport.width < 600,
    });
    if (FAULTS[args.state]) await send('Fetch.enable', { patterns: [{ urlPattern: '*/api/v2/*', requestStage: 'Request' }] });
    await send('Page.navigate', { url: args.url });
    await sleep(300);
    await waitSettled(inflight, evaluate);
    const blank = await evaluate(() => document.body.innerText.trim().length === 0);
    if (blank) throw new Error('page is blank; refusing to record a blank screenshot');
    const height = Math.max(viewport.height, await evaluate(() => Math.ceil(document.documentElement.scrollHeight)));
    const shot = await send('Page.captureScreenshot', {
      format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: viewport.width, height, scale: 1 },
    });
    ws.close();
    return Buffer.from(shot.data, 'base64');
  } finally {
    chrome.kill('SIGKILL');
    await sleep(200);
    rmSync(profile, { recursive: true, force: true });
  }
}


export { captureFull };
