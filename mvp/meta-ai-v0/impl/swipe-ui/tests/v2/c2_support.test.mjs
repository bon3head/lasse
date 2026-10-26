// Shared helpers for C2 tests: a stub root, a scripted fetch, and a live api_v2 server with the feed fixture.
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import assert from 'node:assert/strict';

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
  for (const m of tag.matchAll(/\s(data-[\w-]+|id|aria-label)="([^"]*)"/g)) out[m[1]] = m[2];
  return out;
}

export function buttons(html) {
  return [...html.matchAll(/<button\b[^>]*>/g)].map((m) => {
    const a = attrs(m[0]);
    const dataset = {};
    for (const [k, v] of Object.entries(a)) if (k.startsWith('data-')) dataset[k.slice(5)] = v;
    return { dataset, disabled: /\sdisabled(\s|>|=)/.test(m[0]) };
  });
}

export function button(html, action) {
  return buttons(html).find((b) => b.dataset.action === action);
}

export function click(root, action, html = root.innerHTML) {
  const found = button(html, action);
  if (!found) throw new Error(`no ${action} button in the rendered screen`);
  root.dispatch('click', { target: { closest: () => found, ...found }, preventDefault() {} });
}

export function press(root, key, { inDeck = true } = {}) {
  const event = { key, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, target: { closest: (sel) => (inDeck && sel === '[data-role="deck"]' ? {} : null) } };
  root.dispatch('keydown', event);
  return event;
}

export const jsonResponse = (status, body) => ({ ok: status >= 200 && status < 300, status, json: async () => body });

export const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

export async function waitFor(predicate, ms = 10000) {
  const end = Date.now() + ms;
  while (!predicate()) {
    if (Date.now() > end) throw new Error('waitFor timed out');
    await tick(5);
  }
}

export function apiCard(id, { rank, title = `Paper ${id}`, isExplore = false, repo = null } = {}) {
  return {
    paper: { id, title, authors: ['Ada Lovelace'], abstract: `Abstract of ${id}`, categories: ['cs.LG'], repo_ids: [] },
    rank,
    score: 1 / rank,
    is_explore: isExplore,
    repo,
  };
}

export function repoCard(id, state, label) {
  return {
    id,
    url: `https://github.com/${id}`,
    license: { spdx_id: 'MIT', license_name: 'MIT', state, chip: { label, tone: state, icon: 'x', tooltip: `${label} tooltip` }, code_actions: [], code_actions_enabled: state === 'allow', clean_room_notice_required: state === 'flag' },
  };
}

// A scripted fake of the three v2 feed routes that records every POST.
export function fakeApi({ cards, feedId = 'cold-local-fake', failEvents = 0, failUndo = 0, feedStatus = 200 } = {}) {
  const posts = [];
  let eventFailures = failEvents;
  let undoFailures = failUndo;
  const stack = [];
  const api = {
    feedStatus,
    posts,
    events: () => posts.filter((p) => p.path === '/api/v2/events'),
    undos: () => posts.filter((p) => p.path === '/api/v2/events/undo'),
    gets: [],
    fetch: async (url, init) => {
      const path = String(url).replace(/^https?:\/\/[^/]+/, '').replace(/^http:\/\/api/, '');
      if (!init || !init.method || init.method === 'GET') {
        api.gets.push(path);
        if (api.feedStatus !== 200) return jsonResponse(api.feedStatus, { error: 'x' });
        return jsonResponse(200, { feed: { feed_id: feedId, user_id: 'local', rec_version: 'v1', seed: 0, items: cards.map((c) => ({ paper_id: c.paper.id, rank: c.rank, score: c.score, is_explore: c.is_explore })) }, cards });
      }
      const body = JSON.parse(init.body);
      posts.push({ path, body });
      if (path === '/api/v2/events') {
        if (eventFailures > 0) { eventFailures -= 1; return jsonResponse(500, {}); }
        stack.push(body);
        return jsonResponse(200, { duplicate: false });
      }
      if (undoFailures > 0) { undoFailures -= 1; return jsonResponse(500, {}); }
      const undone = stack.pop() || null;
      return jsonResponse(200, { undone: undone && { paper_id: undone.paper_id, action: undone.action }, event: null });
    },
  };
  return api;
}

const SEED_PY = `
import sys
from datetime import datetime, timedelta, timezone
from impl.backend.tests.test_api_feed import seeded_store, put_profile
store = seeded_store(sys.argv[1], listed_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
put_profile(store, feed_size=int(sys.argv[2]))
`;

export function seedDb(feedSize = 8) {
  const db = join(mkdtempSync(join(tmpdir(), 'c2-')), 'lasse.sqlite3');
  const run = spawnSync('python3', ['-c', SEED_PY, db, String(feedSize)], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`seeding failed: ${run.stderr}`);
  return db;
}

export function readEvents(db) {
  const run = spawnSync('python3', ['-c', 'import sys, json\nfrom impl.backend.store import Store\nprint(json.dumps(Store(sys.argv[1]).list("swipe_event")))', db], { cwd: backendRoot, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(`reading events failed: ${run.stderr}`);
  return JSON.parse(run.stdout);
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

test('support: button lookup reads action and disabled from rendered HTML', () => {
  const html = '<button type="button" data-action="undo" disabled>Undo</button><button type="button" data-action="like">Like</button>';
  assert.equal(button(html, 'undo').disabled, true);
  assert.equal(button(html, 'like').disabled, false);
  assert.equal(button(html, 'save'), undefined);
});
