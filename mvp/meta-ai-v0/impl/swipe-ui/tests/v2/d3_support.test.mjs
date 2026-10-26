// Shared helpers for D3 tests: stub fetch, a clipboard and download capture, and a live offline api_v2.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buttons, stubRoot } from './c1_support.test.mjs';

export { stubRoot };
export const backendRoot = new URL('../../../..', import.meta.url).pathname;
const serveScript = new URL('../../../../../../audit/data/D3/serve_fixture.py', import.meta.url).pathname;
export const fixtureRepo = new URL('../../../handoff/tests/fixtures/repos/py_uv_pytest', import.meta.url).pathname;

export const sha256 = (data) => createHash('sha256').update(data).digest('hex');
export const utf8 = (text) => Buffer.from(text, 'utf8');
export const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

export async function waitFor(predicate, ms = 10000) {
  const end = Date.now() + ms;
  while (!predicate()) {
    if (Date.now() > end) throw new Error('waitFor timed out');
    await tick(10);
  }
}

export function response(status, body) {
  const bytes = body instanceof Uint8Array ? body : utf8(JSON.stringify(body));
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => JSON.parse(Buffer.from(bytes).toString('utf8')),
    text: async () => Buffer.from(bytes).toString('utf8'),
    arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  };
}

export const SHA = 'ab12cd34'.repeat(8);

export function makePackage(overrides = {}) {
  return { paper: { id: '2401.00001', title: 'Fixture Net', version: 1 }, package_sha256: SHA, ...overrides };
}

export function makeRendered(text, agent = 'generic', overrides = {}) {
  return {
    package_sha256: SHA, agent, detection: { gaps: [] }, text, text_sha256: sha256(utf8(text)), ...overrides,
  };
}

// Routes the handoff API from canned handlers. Every call is logged as {method, path, body}.
export function stubApi(handlers = {}) {
  const calls = [];
  const fetch = async (url, init = {}) => {
    const path = url.replace(/^http:\/\/api\.test/, '');
    const method = init.method || 'GET';
    const body = init.body ? JSON.parse(init.body) : null;
    calls.push({ method, path, body });
    const [pathOnly] = path.split('?');
    const handler = handlers[`${method} ${pathOnly}`] || handlers[`${method} ${pathOnly.replace(/[0-9a-f]{64}/, ':sha')}`];
    if (!handler) return response(404, { error: 'not found' });
    return handler({ path, body });
  };
  return { fetch, calls };
}

export function actionButton(html, action) {
  return buttons(html).find((b) => b.dataset.action === action);
}

export function click(root, action) {
  const found = actionButton(root.innerHTML, action);
  if (!found) throw new Error(`no ${action} button in the rendered screen`);
  root.dispatch('click', { target: { closest: () => found, ...found }, preventDefault() {} });
}

export function edit(root, dataset, props, type = 'change') {
  root.dispatch(type, { target: { dataset, ...props, closest() { return this; } } });
}

export const pick = (root, field, value) => edit(root, { field }, { value });

export const stateOf = (root) => /data-state="([^"]*)"/.exec(root.innerHTML)?.[1];

export function stubClipboard() {
  const captured = [];
  const clipboard = { async writeText(text) { captured.push(text); } };
  Object.defineProperty(globalThis, 'navigator', { value: { clipboard }, configurable: true, writable: true });
  return captured;
}

export function failingClipboard(message = 'denied') {
  Object.defineProperty(globalThis, 'navigator', {
    value: { clipboard: { async writeText() { throw new Error(message); } } }, configurable: true, writable: true,
  });
}

export function downloads() {
  const saved = [];
  return { saved, download: async (filename, bytes, mime) => { saved.push({ filename, bytes: Buffer.from(bytes), mime }); } };
}

export function startServer({ flags = 'handoff,ui_v2', agent = 'generic', profile = true } = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'd3-'));
  const db = join(dir, 'lasse.sqlite3');
  const calls = join(dir, 'calls.txt');
  const args = [serveScript, '--db', db, '--port', '0', '--agent', agent, '--calls', calls, ...(profile ? [] : ['--no-profile'])];
  const child = spawn('python3', args, {
    cwd: backendRoot,
    env: { ...process.env, PYTHONUNBUFFERED: '1', PYTHONPATH: backendRoot, LASSE_FLAGS: flags, LASSE_HOME: join(dir, 'home') },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  return new Promise((resolve, reject) => {
    let out = '';
    child.stdout.on('data', (chunk) => {
      out += chunk;
      const m = /serving v2 on (http:\/\/[\d.]+:\d+)/.exec(out);
      if (m) {
        resolve({
          url: m[1],
          fetcherCalls: () => (existsSync(calls) ? readFileSync(calls, 'utf8').split('\n').filter(Boolean) : []),
          stop: () => new Promise((done) => { child.once('exit', done); child.kill(); }),
        });
      }
    });
    let err = '';
    child.stderr.on('data', (chunk) => { err += chunk; });
    child.once('exit', (code) => reject(new Error(`server exited early (${code}): ${err}`)));
    setTimeout(() => reject(new Error('server start timeout')), 15000).unref();
  });
}

import { test } from 'node:test';
import assert from 'node:assert/strict';

test('support: stub fetch routes by method and path and logs bodies', async () => {
  const api = stubApi({ 'POST /api/v2/handoff/package': () => response(200, makePackage()) });
  const res = await api.fetch('http://api.test/api/v2/handoff/package', { method: 'POST', body: '{"paper_id":"x"}' });
  assert.equal((await res.json()).package_sha256, SHA);
  assert.deepEqual(api.calls, [{ method: 'POST', path: '/api/v2/handoff/package', body: { paper_id: 'x' } }]);
  assert.equal((await api.fetch('http://api.test/nowhere')).status, 404);
});
