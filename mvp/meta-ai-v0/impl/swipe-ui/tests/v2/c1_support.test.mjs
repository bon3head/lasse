// Shared helpers for C1 tests: a stub root, rendered-HTML button lookups, a live api_v2 server.
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const backendRoot = new URL('../../../..', import.meta.url).pathname;

export function stubRoot() {
  const listeners = {};
  return {
    innerHTML: '',
    addEventListener(type, fn) {
      (listeners[type] ||= new Set()).add(fn);
    },
    removeEventListener(type, fn) {
      listeners[type]?.delete(fn);
    },
    dispatch(type, event) {
      for (const fn of [...(listeners[type] || [])]) fn(event);
    },
    listenerCount: () => Object.values(listeners).reduce((n, set) => n + set.size, 0),
  };
}

function attrs(tag) {
  const out = {};
  for (const m of tag.matchAll(/\s(data-[\w-]+|id|aria-pressed)="([^"]*)"/g)) out[m[1]] = m[2];
  return out;
}

export function buttons(html) {
  return [...html.matchAll(/<button\b[^>]*>/g)].map((m) => {
    const a = attrs(m[0]);
    const dataset = {};
    for (const [k, v] of Object.entries(a)) {
      if (k.startsWith('data-')) dataset[k.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())] = v.replace(/&quot;/g, '"').replace(/&amp;/g, '&');
    }
    return { id: a.id, dataset, disabled: /\sdisabled(\s|>|=)/.test(m[0]) };
  });
}

export function findButton(html, action, key) {
  return buttons(html).find((b) => b.dataset.action === action && (key === undefined || b.dataset.id === key || b.dataset.topic === key));
}

export function click(root, button) {
  root.dispatch('click', { target: { closest: () => button, ...button }, preventDefault() {} });
}

export function finishButton(html) {
  return buttons(html).find((b) => b.id === 'c1-finish');
}

export async function waitFor(predicate, ms = 10000) {
  const end = Date.now() + ms;
  while (!predicate()) {
    if (Date.now() > end) throw new Error('waitFor timed out');
    await new Promise((r) => setTimeout(r, 10));
  }
}

export function jsonResponse(status, body) {
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}

const SEED_PY = `
import sys
from impl.backend.tests.test_api_profile import seeded_store
seeded_store(sys.argv[1])
`;

export function seedDb() {
  const db = join(mkdtempSync(join(tmpdir(), 'c1-')), 'lasse.sqlite3');
  const run = spawnSync('python3', ['-c', SEED_PY, db], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`seeding failed: ${run.stderr}`);
  return db;
}

export function startServer(db, env = {}) {
  const child = spawn('python3', ['-m', 'impl.backend.api_v2', '--db', db, '--port', '0'], {
    cwd: backendRoot,
    env: { ...process.env, PYTHONUNBUFFERED: '1', ...env },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  return new Promise((resolve, reject) => {
    let out = '';
    child.stdout.on('data', (chunk) => {
      out += chunk;
      const m = /serving v2 on (http:\/\/[\d.]+:\d+)/.exec(out);
      if (m) resolve({ url: m[1], stop: () => new Promise((done) => { child.once('exit', done); child.kill(); }) });
    });
    child.once('exit', (code) => reject(new Error(`server exited early (${code})`)));
    setTimeout(() => reject(new Error('server start timeout')), 15000).unref();
  });
}

import { test } from 'node:test';
import assert from 'node:assert/strict';

test('support: button lookup reads action, key and disabled from rendered HTML', () => {
  const html = '<button type="button" data-action="toggle-seed" data-id="2401.00001" aria-pressed="false" disabled>Add</button>'
    + '<button type="button" class="primary" data-action="finish" id="c1-finish">Finish</button>';
  assert.equal(findButton(html, 'toggle-seed', '2401.00001').disabled, true);
  assert.equal(finishButton(html).disabled, false);
  assert.equal(findButton(html, 'remove-seed'), undefined);
});
