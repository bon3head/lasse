// Shared helpers for C5 tests: a stub root with change/input events, a scripted fake API, and a live api_v2 server.
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import assert from 'node:assert/strict';

export const backendRoot = new URL('../../../..', import.meta.url).pathname;

export const SETTINGS = Object.freeze({ default_agent: 'generic', exploration_on: true, feed_size: 8, sources_on: ['arxiv', 'hf', 'github'] });
export const EMPTY_STATUS = Object.freeze({ by_source: { arxiv: null, hf: null, openalex: null, s2: null, github: null }, stale: true });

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

function dataset(tag) {
  const out = {};
  for (const m of tag.matchAll(/\sdata-([\w-]+)="([^"]*)"/g)) out[m[1].replace(/-(\w)/g, (_, c) => c.toUpperCase())] = m[2];
  return out;
}

export function buttons(html) {
  return [...html.matchAll(/<button\b[^>]*>/g)].map((m) => ({ dataset: dataset(m[0]), disabled: /\sdisabled(\s|>|=)/.test(m[0]) }));
}

export function button(html, action) {
  return buttons(html).find((b) => b.dataset.action === action);
}

export function click(root, action, html = root.innerHTML) {
  const found = button(html, action);
  if (!found) throw new Error(`no ${action} button in the rendered screen`);
  root.dispatch('click', { target: { closest: () => found, ...found }, preventDefault() {} });
}

// Fires a change event the way the browser does: the target is the input itself.
export function edit(root, dataAttrs, props, type = 'change') {
  const target = { dataset: dataAttrs, ...props, closest() { return this; } };
  root.dispatch(type, { target });
}

export const pick = (root, field, value) => edit(root, { field }, { value });
export const toggle = (root, field, checked, extra = {}) => edit(root, { field, ...extra }, { checked });
export const typeConfirm = (root, value) => edit(root, { field: 'confirm' }, { value }, 'input');

export const jsonResponse = (status, body) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body,
  text: async () => (typeof body === 'string' ? body : JSON.stringify(body)),
});

export const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

export async function waitFor(predicate, ms = 10000) {
  const end = Date.now() + ms;
  while (!predicate()) {
    if (Date.now() > end) throw new Error('waitFor timed out');
    await tick(5);
  }
}

// A scripted fake of the five settings routes that records every request.
export function fakeApi({ settings = SETTINGS, status = EMPTY_STATUS, exportText = '{"feeds":[],"handoff_outcomes":[],"profile":null,"swipe_events":[]}', overrides = {} } = {}) {
  const calls = [];
  const api = {
    calls,
    settings: { ...settings },
    puts: () => calls.filter((c) => c.method === 'PUT'),
    posts: (path) => calls.filter((c) => c.method === 'POST' && c.path === path),
    fetch: async (url, init = {}) => {
      const path = String(url).replace(/^https?:\/\/[^/]+/, '');
      const method = init.method || 'GET';
      calls.push({ method, path, body: init.body === undefined ? undefined : JSON.parse(init.body) });
      const key = `${method} ${path}`;
      if (overrides[key]) return overrides[key](init);
      if (key === 'GET /api/v2/settings') return jsonResponse(200, api.settings);
      if (key === 'GET /api/v2/ingest/status') return jsonResponse(200, status);
      if (key === 'PUT /api/v2/settings') {
        api.settings = JSON.parse(init.body);
        return jsonResponse(200, api.settings);
      }
      if (key === 'POST /api/v2/export') return jsonResponse(200, exportText);
      if (key === 'POST /api/v2/delete') return jsonResponse(200, { deleted: true, user_id: 'local' });
      return jsonResponse(404, { error: 'not found' });
    },
  };
  return api;
}

const SEED_PY = `
import json, os, sys
from impl.backend.tests.test_api_settings import fixture_store
from impl.backend.tests.test_api_feed import put_profile
from datetime import datetime, timedelta, timezone
store = fixture_store(sys.argv[1], listed_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
if sys.argv[2] == "profile":
    put_profile(store)
`;

export function seedDb({ profile = true } = {}) {
  const db = join(mkdtempSync(join(tmpdir(), 'c5-')), 'lasse.sqlite3');
  const run = spawnSync('python3', ['-c', SEED_PY, db, profile ? 'profile' : 'none'], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`seeding failed: ${run.stderr}`);
  return db;
}

const READ_PY = `
import json, sys
from impl.backend.store import Store
s = Store(sys.argv[1])
print(json.dumps({
  "profile": s.get("user_profile", "local"),
  "swipe_events": s.list("swipe_event"),
  "feeds": s.list("feed"),
  "papers": len(s.list("paper")),
  "repos": len(s.list("repo")),
}))
`;

export function readDb(db) {
  const run = spawnSync('python3', ['-c', READ_PY, db], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`reading the db failed: ${run.stderr}`);
  return JSON.parse(run.stdout);
}

const EXPORT_PY = `
import sys
from impl.backend.store import Store, canonical_json
s = Store(sys.argv[1])
sys.stdout.buffer.write(canonical_json({
  "profile": s.get("user_profile", "local"),
  "swipe_events": s.list("swipe_event", user_id="local"),
  "feeds": s.list("feed", user_id="local"),
  "handoff_outcomes": s.list("handoff_outcome", user_id="local"),
}))
`;

// What canonical JSON of the stored rows is, computed by Store itself, for byte comparison.
export function canonicalExport(db) {
  const run = spawnSync('python3', ['-c', EXPORT_PY, db], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`export failed: ${run.stderr}`);
  return run.stdout;
}

export function tempLasseHome(lines = null) {
  const home = join(mkdtempSync(join(tmpdir(), 'c5-home-')), 'lasse');
  if (lines) {
    mkdirSync(home, { recursive: true });
    writeFileSync(join(home, 'ingest_runs.jsonl'), lines.map((l) => `${JSON.stringify(l)}\n`).join(''));
  }
  return home;
}

export function runLine(source, finishedAt, extra = {}) {
  return {
    run_id: 'run-1', source, started_at: finishedAt, finished_at: finishedAt, requests: 3, request_cap: 10, min_interval_s: 1,
    stopped_by_budget: false, papers_new: 4, papers_dup: 1, assumptions: [], ...extra,
  };
}

export function startServer(db, lasseHome, env = {}) {
  if (!lasseHome) throw new Error('tests must pass a temp LASSE_HOME, never the real ~/.lasse');
  const child = spawn('python3', ['-m', 'impl.backend.api_v2', '--db', db, '--port', '0'], {
    cwd: backendRoot,
    env: { ...process.env, PYTHONUNBUFFERED: '1', LASSE_HOME: lasseHome, LASSE_FLAGS: '', ...env },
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

test('support: button lookup reads action and disabled from rendered HTML', () => {
  const html = '<button type="button" data-action="save" disabled>Save</button><button type="button" data-action="export">Export</button>';
  assert.equal(button(html, 'save').disabled, true);
  assert.equal(button(html, 'export').disabled, false);
  assert.equal(button(html, 'delete'), undefined);
});

test('support: the live server refuses to start without a temp LASSE_HOME', () => {
  assert.throws(() => startServer('x.sqlite3', ''), /temp LASSE_HOME/);
});
