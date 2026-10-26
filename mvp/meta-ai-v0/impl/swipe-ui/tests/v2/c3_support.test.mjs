// Shared helpers for C3 tests: a stub root, a scripted library API, and live-server helpers (C2's seeded feed fixture).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { jsonResponse, readEvents, seedDb, startServer, stubRoot, tick, waitFor } from './c2_support.test.mjs';

export { jsonResponse, readEvents, seedDb, startServer, stubRoot, tick, waitFor };

function attrs(tag) {
  const out = {};
  for (const m of tag.matchAll(/\s(data-[\w-]+|value|name)="([^"]*)"/g)) out[m[1]] = m[2];
  return out;
}

export function datasetOf(tag) {
  const dataset = {};
  for (const [k, v] of Object.entries(attrs(tag))) {
    if (k.startsWith('data-')) dataset[k.slice(5).replace(/-(\w)/g, (_m, c) => c.toUpperCase())] = v;
  }
  return dataset;
}

export function actions(html, action) {
  return [...html.matchAll(/<button\b[^>]*>/g)]
    .map((m) => ({ dataset: datasetOf(m[0]), disabled: /\sdisabled(\s|>|=)/.test(m[0]) }))
    .filter((b) => b.dataset.action === action);
}

export function click(root, action, paperId, html = root.innerHTML) {
  const found = actions(html, action).find((b) => paperId === undefined || b.dataset.paperId === paperId);
  if (!found) throw new Error(`no ${action} button for ${paperId} in the rendered screen`);
  root.dispatch('click', { target: { closest: () => ({ dataset: found.dataset }) }, preventDefault() {} });
}

export function type(root, role, value) {
  root.dispatch(role === 'filter' ? 'input' : 'change', { target: { dataset: { role }, value } });
}

export const titles = (html) => [...html.matchAll(/<li class="paper" data-paper-id="([^"]*)"/g)].map((m) => m[1]);

export function paper(id, title, { listed = '2026-01-10T00:00:00+00:00', authors = ['Ada Lovelace'], abstract = `Abstract of ${id}` } = {}) {
  return { id, title, authors, abstract, categories: ['cs.LG'], listed_at: listed, repo_ids: [] };
}

// A scripted fake of the two library routes. `saved` is an ordered list of {paper, saved_at}.
export function fakeApi({ saved, libraryStatus = 200, unsaveStatus = 200, unsaveFailures = 0 } = {}) {
  const state = { saved: [...saved], libraryStatus, unsaveStatus, unsaveFailures };
  const api = {
    state,
    gets: [],
    posts: [],
    fetch: async (url, init) => {
      const path = String(url).replace(/^https?:\/\/[^/]+/, '');
      if (!init || !init.method || init.method === 'GET') {
        api.gets.push(path);
        if (state.libraryStatus !== 200) return jsonResponse(state.libraryStatus, { error: 'x' });
        const params = new URL(url).searchParams;
        const sort = params.get('sort');
        const order = params.get('order');
        const needle = (params.get('q') || '').toLowerCase();
        const key = (i) => (sort === 'listed_at' ? i.paper.listed_at : i.saved_at);
        let items = state.saved.filter((i) => !needle || [i.paper.title, i.paper.abstract, ...i.paper.authors].some((t) => t.toLowerCase().includes(needle)));
        items = [...items].sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0));
        if (order === 'desc') items.reverse();
        return jsonResponse(200, { items, count: items.length });
      }
      const body = JSON.parse(init.body);
      api.posts.push({ path, body });
      if (state.unsaveFailures > 0) {
        state.unsaveFailures -= 1;
        return jsonResponse(500, { error: 'x' });
      }
      if (state.unsaveStatus !== 200) return jsonResponse(state.unsaveStatus, { error: 'x' });
      state.saved = state.saved.filter((i) => i.paper.id !== body.paper_id);
      return jsonResponse(200, { event: { action: 'unsave', paper_id: body.paper_id } });
    },
  };
  return api;
}

export async function postJson(base, path, body) {
  const res = await fetch(`${base}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
}

test('support: action lookup reads dataset and disabled from rendered HTML', () => {
  const html = '<button type="button" data-action="unsave" data-paper-id="a.1" disabled>Unsave</button><button type="button" data-action="handoff" data-paper-id="a.1">Go</button>';
  assert.equal(actions(html, 'unsave')[0].disabled, true);
  assert.equal(actions(html, 'unsave')[0].dataset.paperId, 'a.1');
  assert.equal(actions(html, 'handoff')[0].disabled, false);
  assert.equal(actions(html, 'retry').length, 0);
});
