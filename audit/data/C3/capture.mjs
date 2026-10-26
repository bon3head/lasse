// C3 library screenshots: normal (four saved papers), empty (nothing saved), error (500 + Retry) at both viewports.
// Usage: node audit/data/C3/capture.mjs [out-dir]   (default: audit/data/C3/screens)
// Read-only pattern after qa/u5-baseline-capture.mjs: serves swipe-ui/src/library/harness.html and api_v2 (LASSE_QA=1, LASSE_FLAGS=ui_v2).
import { createHash } from 'node:crypto';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = join(here, '../../..');
const mvp = join(repoRoot, 'mvp/meta-ai-v0');
const uiRoot = join(mvp, 'impl/swipe-ui');
const outDir = process.argv[2] || join(here, 'screens');
mkdirSync(outDir, { recursive: true });

const VIEWPORTS = [
  { id: '390x844', width: 390, height: 844 },
  { id: '1280x800', width: 1280, height: 800 },
];
const STATES = [
  { state: 'normal', fault: null, expect: { state: 'normal', text: ['Generate handoff', 'Unsave', 'Retrieval-Augmented Fine-Tuning', '4 saved'] } },
  { state: 'empty', fault: 'empty', expect: { state: 'empty', text: ['Nothing saved yet', 'Go to feed'] } },
  { state: 'error', fault: '500', expect: { state: 'error', text: ['500', 'Retry'] } },
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const sha256File = (p) => createHash('sha256').update(readFileSync(p)).digest('hex');

function freePort() {
  return new Promise((resolve, reject) => {
    const srv = createServer();
    srv.once('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

async function waitHttp(url) {
  for (let i = 0; i < 60; i += 1) {
    try {
      await fetch(url);
      return;
    } catch {
      await sleep(200);
    }
  }
  throw new Error(`server did not start: ${url}`);
}

async function shot(viewport, url, expect, chromePort) {
  const profile = `/tmp/c3-chrome-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  const chrome = spawn(process.env.CHROME || 'google-chrome', [
    '--headless=new', '--no-sandbox', `--window-size=${viewport.width},${viewport.height}`,
    `--remote-debugging-port=${chromePort}`, `--user-data-dir=${profile}`, 'about:blank',
  ], { stdio: 'ignore' });
  try {
    let wsUrl;
    for (let i = 0; i < 60 && !wsUrl; i += 1) {
      try {
        const list = await (await fetch(`http://127.0.0.1:${chromePort}/json`)).json();
        wsUrl = list.find((t) => t.type === 'page')?.webSocketDebuggerUrl;
      } catch {}
      if (!wsUrl) await sleep(200);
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
    const evaluate = async (fn) => (await send('Runtime.evaluate', { expression: `(${fn})()`, returnByValue: true, awaitPromise: true }))?.result?.value;
    await send('Emulation.setDeviceMetricsOverride', {
      width: viewport.width, height: viewport.height, deviceScaleFactor: 1, mobile: viewport.width < 600,
    });
    await send('Page.navigate', { url });
    let seen = null;
    for (let i = 0; i < 50; i += 1) {
      seen = await evaluate(() => {
        const el = document.querySelector('[data-screen="library"]');
        return el ? { state: el.dataset.state, text: el.textContent } : null;
      });
      if (seen && seen.state === expect.state) break;
      await sleep(200);
    }
    if (!seen || seen.state !== expect.state) throw new Error(`expected state ${expect.state}, saw ${JSON.stringify(seen && seen.state)}`);
    for (const needle of expect.text) {
      if (!seen.text.includes(needle)) throw new Error(`state ${expect.state} is missing text "${needle}"`);
    }
    await sleep(300);
    const out = await send('Page.captureScreenshot', { format: 'png' });
    if (!out?.data) throw new Error('screenshot missing data');
    ws.close();
    return Buffer.from(out.data, 'base64');
  } finally {
    chrome.kill('SIGKILL');
    await sleep(300);
    rmSync(profile, { recursive: true, force: true });
  }
}

async function main() {
  const db = `/tmp/c3-fixture-${process.pid}.sqlite3`;
  rmSync(db, { force: true });
  const seeded = spawnSync('python3', [join(here, 'seed_fixture.py'), db], { cwd: mvp, env: { ...process.env, PYTHONPATH: mvp }, encoding: 'utf8' });
  if (seeded.status !== 0) throw new Error(seeded.stderr || seeded.stdout);

  const [staticPort, apiPort, chromePort] = [await freePort(), await freePort(), await freePort()];
  const staticSrv = spawn('python3', ['-m', 'http.server', String(staticPort), '--bind', '127.0.0.1'], { cwd: uiRoot, stdio: 'ignore' });
  const apiSrv = spawn('python3', ['-m', 'impl.backend.api_v2', '--db', db, '--port', String(apiPort)], {
    cwd: mvp, stdio: 'ignore', env: { ...process.env, PYTHONPATH: mvp, LASSE_QA: '1', LASSE_FLAGS: 'ui_v2' },
  });
  try {
    await waitHttp(`http://127.0.0.1:${staticPort}/src/library/harness.html`);
    await waitHttp(`http://127.0.0.1:${apiPort}/api/v2/health`);
    const manifest = [];
    for (const vp of VIEWPORTS) {
      for (const s of STATES) {
        const q = new URLSearchParams({ api2: `http://127.0.0.1:${apiPort}` });
        if (s.fault) q.set('fault', s.fault);
        const url = `http://127.0.0.1:${staticPort}/src/library/harness.html?${q}`;
        const png = await shot(vp, url, s.expect, chromePort);
        const file = `library-${s.state}__${vp.id}.png`;
        writeFileSync(join(outDir, file), png);
        writeFileSync(`${join(outDir, file)}.b64`, png.toString('base64'));
        manifest.push({ screen: 'library', state: s.state, viewport: vp.id, file, sha256: sha256File(join(outDir, file)) });
        console.log(JSON.stringify({ state: s.state, viewport: vp.id, file }));
      }
    }
    writeFileSync(join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
    const sums = manifest.map((m) => `${m.sha256}  ${m.file}`).sort((a, b) => a.split('  ')[1].localeCompare(b.split('  ')[1]));
    writeFileSync(join(outDir, 'SHA256SUMS'), `${sums.join('\n')}\n`);
  } finally {
    staticSrv.kill('SIGKILL');
    apiSrv.kill('SIGKILL');
    rmSync(db, { force: true });
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
