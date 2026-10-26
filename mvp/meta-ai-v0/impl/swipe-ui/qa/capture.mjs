// Shared screenshot tool: one real running-app screen, one state, one viewport, over CDP.
// Usage: node qa/capture.mjs --url <page> --screen <id> --state normal|empty|error --viewport 390x844|1280x800
//          --out <png> --manifest <json> [--persona p --seed n --rec-version v --feed-id f] [--b64]
// empty and error come from the v2 API fault hooks (LASSE_QA=1 on the API server): the tool adds
// _fault=empty or _fault=500 to every /api/v2/ request except /flags and /health.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, relative, resolve } from 'node:path';

const STATES = ['normal', 'empty', 'error'];
const VIEWPORTS = { '390x844': { width: 390, height: 844 }, '1280x800': { width: 1280, height: 800 } };
const FAULTS = { empty: 'empty', error: '500' };
const UNFAULTED = /\/api\/v2\/(flags|health)(\?|$)/;

export function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (!arg.startsWith('--')) throw new Error(`unexpected argument: ${arg}`);
    const key = arg.slice(2);
    if (key === 'b64') {
      out.b64 = true;
    } else {
      i += 1;
      if (i >= argv.length) throw new Error(`missing value for ${arg}`);
      out[key] = argv[i];
    }
  }
  for (const required of ['url', 'screen', 'state', 'viewport', 'out', 'manifest']) {
    if (!out[required]) throw new Error(`missing --${required}`);
  }
  if (!STATES.includes(out.state)) throw new Error(`--state must be one of ${STATES.join('|')}`);
  if (!VIEWPORTS[out.viewport]) throw new Error(`--viewport must be one of ${Object.keys(VIEWPORTS).join('|')}`);
  return out;
}

export function faultUrl(url, state) {
  const fault = FAULTS[state];
  if (!fault || !/\/api\/v2\//.test(url) || UNFAULTED.test(url)) return url;
  return `${url}${url.includes('?') ? '&' : '?'}_fault=${fault}`;
}

export function manifestEntry(args, sha256, manifestPath) {
  const entry = {
    screen: args.screen,
    state: args.state,
    viewport: args.viewport,
    file: relative(dirname(resolve(manifestPath)), resolve(args.out)),
    sha256,
  };
  if (args.persona !== undefined) entry.persona = args.persona;
  if (args.seed !== undefined) entry.seed = Number(args.seed);
  if (args['rec-version'] !== undefined) entry.rec_version = args['rec-version'];
  if (args['feed-id'] !== undefined) entry.feed_id = args['feed-id'];
  return entry;
}

export function appendManifest(manifestPath, entry) {
  const existing = existsSync(manifestPath) ? JSON.parse(readFileSync(manifestPath, 'utf8')) : [];
  const same = (e) => e.screen === entry.screen && e.state === entry.state && e.viewport === entry.viewport;
  const next = [...existing.filter((e) => !same(e)), entry];
  writeFileSync(manifestPath, `${JSON.stringify(next, null, 2)}\n`);
}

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

export async function capture(args) {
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
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    ws.close();
    return Buffer.from(shot.data, 'base64');
  } finally {
    chrome.kill('SIGKILL');
    await sleep(200);
    rmSync(profile, { recursive: true, force: true });
  }
}

export async function run(argv) {
  const args = parseArgs(argv);
  const png = await capture(args);
  mkdirSync(dirname(resolve(args.out)), { recursive: true });
  writeFileSync(args.out, png);
  const sha256 = createHash('sha256').update(png).digest('hex');
  mkdirSync(dirname(resolve(args.manifest)), { recursive: true });
  appendManifest(args.manifest, manifestEntry(args, sha256, args.manifest));
  if (args.b64) {
    writeFileSync(`${args.out}.b64`, png.toString('base64'));
    const sumsPath = `${dirname(resolve(args.out))}/SHA256SUMS`;
    const lines = existsSync(sumsPath) ? readFileSync(sumsPath, 'utf8').split('\n').filter(Boolean) : [];
    const name = basename(args.out);
    const next = [...lines.filter((l) => !l.endsWith(`  ${name}`)), `${sha256}  ${name}`].sort((a, b) => a.split('  ')[1].localeCompare(b.split('  ')[1]));
    writeFileSync(sumsPath, `${next.join('\n')}\n`);
  }
  console.log(`${args.screen} ${args.state} ${args.viewport} ${sha256}`);
  return sha256;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  run(process.argv.slice(2)).catch((err) => {
    console.error(err.message);
    process.exit(1);
  });
}
