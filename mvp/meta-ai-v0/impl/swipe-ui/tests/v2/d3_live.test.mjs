// D3 against a real api_v2 process (offline: fake fetchers, D1's fixture paper, temp SQLite). Nothing here touches the network.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mount } from '../../src/handoff/index.js';
import {
  actionButton, click, downloads, edit, fixtureRepo, pick, sha256, startServer, stateOf, stubClipboard, stubRoot, tick, utf8, waitFor,
} from './d3_support.test.mjs';

async function open(server, extra = {}) {
  const root = stubRoot();
  const sink = downloads();
  const handle = mount(root, { api2: server.url, flags: { ui_v2: true, handoff: true }, params: { id: '2401.00001' }, download: sink.download, ...extra });
  await handle.ready;
  return { root, handle, sink };
}

const settled = async (root, state) => waitFor(() => stateOf(root) === state);

async function through(root, { agent, repo } = {}) {
  click(root, 'generate');
  await settled(root, 'target');
  if (agent) pick(root, 'agent', agent);
  if (repo) edit(root, { field: 'repo_path' }, { value: repo }, 'input');
  click(root, 'preview');
  await waitFor(() => stateOf(root) === 'preview' || /data-message="bad"/.test(root.innerHTML));
}

test('live: copy, .md and .json all agree with the server, byte for byte and hash for hash', async () => {
  const server = await startServer();
  try {
    const captured = stubClipboard();
    const { root, sink } = await open(server);
    await through(root, { agent: 'claude_code', repo: fixtureRepo });
    assert.equal(stateOf(root), 'preview');
    click(root, 'to-export');
    click(root, 'copy');
    await waitFor(() => captured.length === 1);
    click(root, 'download-md');
    await waitFor(() => sink.saved.length === 1);
    click(root, 'download-json');
    await waitFor(() => sink.saved.length === 2);
    const [md, json] = sink.saved;

    const rendered = await (await fetch(`${server.url}/api/v2/handoff/render`, {
      method: 'POST', body: JSON.stringify({ package_sha256: json.filename.slice('lasse_package_'.length, -'.json'.length), agent: 'claude_code', repo_path: fixtureRepo }),
    })).json();
    assert.equal(sha256(utf8(captured[0])), rendered.text_sha256);
    assert.deepEqual(Buffer.from(captured[0], 'utf8'), md.bytes);
    assert.equal(sha256(md.bytes), rendered.text_sha256);
    assert.equal(md.filename, `lasse_prompt_${rendered.package_sha256.slice(0, 8)}_claude_code.md`);
    assert.equal(json.filename, `lasse_package_${rendered.package_sha256}.json`);
    assert.equal(sha256(json.bytes), rendered.package_sha256);
    assert.equal('package_sha256' in JSON.parse(json.bytes.toString('utf8')), false);
    assert.match(root.innerHTML, /claude -p &quot;\$\(cat lasse_prompt_[0-9a-f]{8}_claude_code\.md\)&quot;/);
    assert.ok(actionButton(root.innerHTML, 'mark-outcome'));
  } finally {
    await server.stop();
  }
});

test('live: the default agent comes from stored settings, and a different stored value wins on the next mount', async () => {
  for (const agent of ['codex', 'claude_code']) {
    const server = await startServer({ agent });
    try {
      const { root } = await open(server);
      click(root, 'generate');
      await settled(root, 'target');
      assert.match(root.innerHTML, new RegExp(`<option value="${agent}" selected>`));
    } finally {
      await server.stop();
    }
  }
});

test('live: no profile yet (settings 404) preselects generic', async () => {
  const server = await startServer({ profile: false });
  try {
    const { root } = await open(server);
    click(root, 'generate');
    await settled(root, 'target');
    assert.match(root.innerHTML, /<option value="generic" selected>/);
  } finally {
    await server.stop();
  }
});

test('live: a second Generate for the same paper and version does not call the fetchers again', async () => {
  const server = await startServer();
  try {
    const first = await open(server);
    click(first.root, 'generate');
    await settled(first.root, 'target');
    const after = server.fetcherCalls();
    assert.deepEqual(after, ['pdf', 'files org/allow-repo', 'files org/block-repo', 'files org/flag-repo']);
    first.handle.destroy();
    const second = await open(server);
    click(second.root, 'generate');
    await settled(second.root, 'target');
    assert.deepEqual(server.fetcherCalls(), after);
  } finally {
    await server.stop();
  }
});

test('live: a bad repo path is a 400 on Target naming the path, and nothing is rendered', async () => {
  const server = await startServer();
  try {
    const { root } = await open(server);
    await through(root, { repo: '/no/such/dir' });
    assert.equal(stateOf(root), 'target');
    assert.match(root.innerHTML, /repo_path does not exist: \/no\/such\/dir/);
    click(root, 'preview');
    await tick(300);
    assert.equal(stateOf(root), 'target');
  } finally {
    await server.stop();
  }
});

test('live: with the server flag handoff off, Generate is an error that says so and nothing is built', async () => {
  const server = await startServer({ flags: 'ui_v2' });
  try {
    const { root } = await open(server);
    click(root, 'generate');
    await settled(root, 'error');
    assert.match(root.innerHTML, /flag handoff is off/);
    assert.ok(actionButton(root.innerHTML, 'retry'));
    assert.deepEqual(server.fetcherCalls(), []);
  } finally {
    await server.stop();
  }
});

test('live: an unknown paper id is an error screen with Retry', async () => {
  const server = await startServer();
  try {
    const { root } = await open(server, { params: { id: '2499.99999' } });
    click(root, 'generate');
    await settled(root, 'error');
    assert.match(root.innerHTML, /unknown paper: 2499\.99999/);
  } finally {
    await server.stop();
  }
});
