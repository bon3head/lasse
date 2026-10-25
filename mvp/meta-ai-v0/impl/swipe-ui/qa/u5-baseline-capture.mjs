// U5 v1 baseline: 7 app states x 2 viewports (PLAN_V2_AMENDMENT_2 pairing metadata).
// Usage: node qa/u5-baseline-capture.mjs <out-dir> <git-commit>
import { createHash } from 'node:crypto';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [outDir, commit] = process.argv.slice(2);
if (!outDir || !commit) {
  console.error('usage: node qa/u5-baseline-capture.mjs <out-dir> <git-commit>');
  process.exit(2);
}
mkdirSync(outDir, { recursive: true });

const PERSONA = 'p_baseline';
const SEED = 42;
const VIEWPORTS = [
  { id: '390x844', width: 390, height: 844 },
  { id: '1280x800', width: 1280, height: 800 },
];
const STATES = [
  'feed-top-card',
  'card-expanded',
  'card-no-code-chip',
  'swipe-preview-overlay',
  'loading',
  'empty',
  'error',
];

const repoRoot = new URL('../../../../..', import.meta.url).pathname;
const mvp = join(repoRoot, 'mvp/meta-ai-v0');
const uiRoot = new URL('..', import.meta.url).pathname;
const dbPath = '/tmp/u5-baseline.sqlite3';
const staticPort = 5173;
const apiPort = 8000;
const slowApiPort = 8001;
const emptyDb = '/tmp/u5-empty.sqlite3';

function sha256File(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

function prepDbs() {
  const py = `
import json, urllib.error, urllib.request
from pathlib import Path
from impl.backend.pipeline import Ingest, PaperStore
snap = json.loads(Path('impl/backend/tests/snapshots/live_ingest.json').read_text())
def replay(url, headers=None):
    r = snap['responses'][url]
    if r['status'] != 200:
        raise urllib.error.HTTPError(url, r['status'], 'recorded', {}, None)
    return r['body'].encode()
store = PaperStore('${dbPath}')
Ingest(store, fetch=replay, sleeper=lambda s: None).run(**snap['args'])
import os
os.path.exists('${emptyDb}') and os.remove('${emptyDb}')
PaperStore('${emptyDb}')
print('dbs ready')
`;
  const r = spawnSync('python3', ['-c', py], { cwd: mvp, encoding: 'utf8' });
  if (r.status !== 0) {
    console.error(r.stderr || r.stdout);
    process.exit(1);
  }
}

function startProc(cmd, args, opts = {}) {
  const child = spawn(cmd, args, { stdio: opts.stdio || 'pipe', ...opts });
  return child;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function withChrome(viewport, fn) {
  const profile = `/tmp/u5-chrome-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  const chrome = spawn(process.env.CHROME || 'google-chrome', [
    '--headless=new', '--no-sandbox', `--window-size=${viewport.width},${viewport.height}`,
    '--remote-debugging-port=9333', `--user-data-dir=${profile}`, 'about:blank',
  ], { stdio: 'ignore' });
  try {
    let wsUrl;
    for (let i = 0; i < 60; i += 1) {
      try {
        const list = await (await fetch('http://127.0.0.1:9333/json')).json();
        const page = list.find((t) => t.type === 'page');
        if (page) { wsUrl = page.webSocketDebuggerUrl; break; }
      } catch {}
      await sleep(200);
    }
    if (!wsUrl) throw new Error('chrome did not start');
    const ws = new WebSocket(wsUrl);
    await new Promise((r) => ws.addEventListener('open', r, { once: true }));
    let nextId = 0;
    const pending = new Map();
    ws.addEventListener('message', (e) => {
      const msg = JSON.parse(e.data);
      if (pending.has(msg.id)) pending.get(msg.id)(msg.result ?? msg);
    });
    const send = (method, params = {}) => new Promise((r) => {
      const id = ++nextId;
      pending.set(id, r);
      ws.send(JSON.stringify({ id, method, params }));
    });
    const evaluate = async (fn, ...args) => {
      const expr = `(${fn})(${args.map((a) => JSON.stringify(a)).join(',')})`;
      const out = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
      return out?.result?.value;
    };
    await send('Emulation.setDeviceMetricsOverride', {
      width: viewport.width, height: viewport.height, deviceScaleFactor: 1, mobile: viewport.width < 600,
    });
    const shot = await fn({ send, evaluate });
    ws.close();
    return shot;
  } finally {
    chrome.kill('SIGKILL');
    await sleep(300);
  }
}

async function waitForCard(evaluate) {
  for (let i = 0; i < 80; i += 1) {
    if (await evaluate(() => document.querySelector('.card') !== null)) return;
    await sleep(200);
  }
}

async function cardCenter(send, evaluate) {
  const rect = await evaluate(() => {
    const card = document.querySelector('.card');
    if (!card) return null;
    const r = card.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  });
  return rect;
}

async function dragCard(send, evaluate, dx) {
  const center = await cardCenter(send, evaluate);
  if (!center) return;
  const { x, y } = center;
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: x + dx, y, button: 'left' });
  await sleep(250);
}

async function captureState(state, viewport, pageUrl, apiUrl) {
  return withChrome(viewport, async ({ send, evaluate }) => {
    await send('Page.navigate', { url: `${pageUrl}?api=${encodeURIComponent(apiUrl)}&user=${encodeURIComponent(PERSONA)}` });
    if (state === 'feed-top-card') {
      await waitForCard(evaluate);
    } else if (state === 'card-expanded') {
      await waitForCard(evaluate);
      await evaluate(() => document.getElementById('deck').focus());
      await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
      await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 });
      await sleep(400);
    } else if (state === 'card-no-code-chip') {
      for (let i = 0; i < 80; i += 1) {
        const ok = await evaluate(() => {
          const card = document.querySelector('.card');
          return card && card.querySelector('.chip.nocode') !== null;
        });
        if (ok) break;
        await evaluate(() => {
          const card = document.querySelector('.card');
          if (!card) return false;
          const deck = document.getElementById('deck');
          const rect = card.getBoundingClientRect();
          const x = rect.left + rect.width / 2;
          const y = rect.top + rect.height / 2;
          for (const type of ['pointerDown', 'pointerUp']) {
            deck.dispatchEvent(new PointerEvent(type, { clientX: x + 120, clientY: y, bubbles: true, pointerId: 1 }));
          }
          return true;
        });
        await sleep(350);
      }
    } else if (state === 'swipe-preview-overlay') {
      await waitForCard(evaluate);
      await dragCard(send, evaluate, 120);
    } else if (state === 'loading') {
      await waitForCard(evaluate);
      for (let i = 0; i < 5; i += 1) {
        await evaluate(() => document.querySelector('[data-direction="left"]')?.click());
        await sleep(150);
      }
      for (let i = 0; i < 5; i += 1) {
        await evaluate(() => document.querySelector('[data-direction="left"]')?.click());
        await sleep(80);
      }
      for (let i = 0; i < 80; i += 1) {
        const snap = await evaluate(() => ({
          text: document.getElementById('status')?.textContent || '',
          cards: document.querySelectorAll('.card').length,
        }));
        if (snap?.text?.includes('Loading more papers')) break;
        await sleep(100);
      }
    } else if (state === 'empty') {
      for (let i = 0; i < 60; i += 1) {
        const text = String(await evaluate(() => document.getElementById('status')?.textContent ?? '') ?? '');
        if (text.includes('No more papers right now')) break;
        await sleep(250);
      }
    } else if (state === 'error') {
      for (let i = 0; i < 40; i += 1) {
        const text = String(await evaluate(() => document.getElementById('status')?.textContent ?? '') ?? '');
        if (text.startsWith('Could not reach the feed at')) break;
        await sleep(250);
      }
    }
    const meta = await evaluate(() => ({
      status: document.getElementById('status').textContent,
      expanded: document.querySelector('.card.expanded') !== null,
      nocode: document.querySelector('.chip.nocode') !== null,
      overlay: document.querySelector('.card .overlay')?.textContent || '',
      hasCard: document.querySelector('.card') !== null,
    }));
    await sleep(400);
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    const data = shot?.data;
    if (!data) throw new Error(`screenshot missing data for ${state}/${viewport.width}`);
    return { meta, png: data };
  });
}

function startSlowApi() {
  const py = `
import json, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        time.sleep(3)
        q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
        body = json.dumps({"user": q.get("user","u"), "seed": int(q.get("seed","0")), "cards": []}).encode()
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
HTTPServer(("127.0.0.1", ${slowApiPort}), H).serve_forever()
`;
  return startProc('python3', ['-c', py]);
}

async function main() {
  prepDbs();
  const staticSrv = startProc('python3', ['-m', 'http.server', String(staticPort), '--bind', '127.0.0.1'], { cwd: uiRoot });
  const fixtureApi = join(uiRoot, 'qa/u5-fixture-api.py');
  const apiEnv = { ...process.env, PYTHONPATH: mvp, U5_SLOW_MS: '6000' };
  const apiSrv = startProc('python3', [fixtureApi, dbPath, String(apiPort)], { cwd: mvp, env: apiEnv });
  const emptyApi = startProc('python3', [fixtureApi, emptyDb, '8002', '--empty'], { cwd: mvp, env: apiEnv });
  await sleep(2500);

  const pageUrl = `http://127.0.0.1:${staticPort}/index.html`;
  const apiUrl = `http://127.0.0.1:${apiPort}`;
  const manifest = [];

  for (const vp of VIEWPORTS) {
    for (const state of STATES) {
      let api = apiUrl;
      let slow = null;
      if (state === 'loading') {
        slow = startSlowApi();
        await sleep(200);
        api = `http://127.0.0.1:${slowApiPort}`;
      } else if (state === 'empty') {
        api = 'http://127.0.0.1:8002';
      } else if (state === 'error') {
        api = 'http://127.0.0.1:9';
      }
      const file = `${state}__${vp.id}.png`;
      const path = join(outDir, file);
      const { meta, png } = await captureState(state, vp, pageUrl, api);
      writeFileSync(path, Buffer.from(png, 'base64'));
      if (slow) slow.kill('SIGKILL');
      manifest.push({
        state,
        viewport: vp.id,
        persona: PERSONA,
        seed: SEED,
        file,
        sha256: sha256File(path),
        commit,
      });
      console.log(JSON.stringify({ state, viewport: vp.id, meta }));
    }
  }

  writeFileSync(join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
  staticSrv.kill('SIGKILL');
  apiSrv.kill('SIGKILL');
  emptyApi.kill('SIGKILL');
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
