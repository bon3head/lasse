// D3 handoff screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags, hash, params}.
// Steps: Generate -> Target -> Preview -> Export. With flag handoff not true the screen shows "Handoff is off" and makes no fetch.
import {
  DEFAULT_AGENT, defaultAgentFrom, errorMessage, isAgent, jsonFilename, mdFilename, sha256Hex, textBytes,
} from './model.js';
import { renderError, renderLoading, renderOff, renderScreen } from './render.js';

function browserDownload(filename, bytes, mime) {
  const blob = new Blob([bytes], { type: mime });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function readError(res) {
  let body = null;
  try {
    body = await res.json();
  } catch {
    // Keep the status-code message.
  }
  return errorMessage(res.status, body);
}

export function paperIdOf(ctx) {
  if (ctx.params && typeof ctx.params.id === 'string' && ctx.params.id) return ctx.params.id;
  const m = /^#\/handoff\/([^?]+)/.exec(String(ctx.hash || ''));
  if (!m) return '';
  try {
    return decodeURIComponent(m[1]);
  } catch {
    return m[1];
  }
}

export function mount(rootEl, ctx = {}) {
  if (!ctx.flags || ctx.flags.handoff !== true) {
    rootEl.innerHTML = renderOff();
    return { ready: Promise.resolve(), destroy() {} };
  }
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const download = ctx.download || browserDownload;
  const base = String(ctx.api2 || '').replace(/\/+$/, '');
  const url = (path) => `${base}${path}`;
  const view = {
    step: 'generate', paperId: paperIdOf(ctx), package: null, agent: DEFAULT_AGENT, repoPath: '', rendered: null,
    renderedRepoPath: null, busy: false, targetError: null, note: null, exported: false, outcomeNote: null,
  };
  let destroyed = false;
  let picked = false;
  let outcomeHandle = null;

  const paint = () => {
    if (!destroyed) rootEl.innerHTML = renderScreen(view);
  };
  const show = (html) => {
    if (!destroyed) rootEl.innerHTML = html;
  };
  paint();

  async function loadDefaultAgent() {
    try {
      const res = await doFetch(url('/api/v2/settings'));
      if (!res.ok) return;
      const agent = defaultAgentFrom(await res.json());
      if (!picked) view.agent = agent;
    } catch {
      // No settings: the default stays generic.
    }
  }
  const agentReady = loadDefaultAgent();

  async function generate() {
    if (view.busy) return;
    view.busy = true;
    show(renderLoading('Building the handoff package\u2026'));
    try {
      const res = await doFetch(url('/api/v2/handoff/package'), {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ paper_id: view.paperId }),
      });
      if (!res.ok) throw new Error(await readError(res));
      const pkg = await res.json();
      if (!pkg || typeof pkg.package_sha256 !== 'string' || typeof pkg.paper?.title !== 'string') {
        throw new Error('The server sent a package this screen cannot read.');
      }
      await agentReady;
      view.package = pkg;
      view.step = 'target';
      view.busy = false;
      paint();
    } catch (err) {
      view.busy = false;
      const message = err instanceof TypeError ? 'The server could not be reached.' : err.message;
      show(renderError(view, `Could not build the package. ${message}`));
    }
  }

  async function preview() {
    if (view.busy) return;
    view.busy = true;
    view.targetError = null;
    const repoPath = view.repoPath.trim();
    show(renderLoading('Rendering the prompt\u2026'));
    try {
      const res = await doFetch(url('/api/v2/handoff/render'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ package_sha256: view.package.package_sha256, agent: view.agent, repo_path: repoPath || null }),
      });
      if (!res.ok) throw new Error(await readError(res));
      const rendered = await res.json();
      if (typeof rendered?.text !== 'string' || typeof rendered.text_sha256 !== 'string') throw new Error('The server sent a prompt this screen cannot read.');
      const digest = await sha256Hex(textBytes(rendered.text));
      if (digest !== null && digest !== rendered.text_sha256) throw new Error('The prompt did not match its hash, so it was not used.');
      view.rendered = rendered;
      view.renderedRepoPath = repoPath;
      view.step = 'preview';
      view.note = null;
      view.exported = false;
    } catch (err) {
      view.targetError = err instanceof TypeError ? 'The server could not be reached.' : err.message;
    }
    view.busy = false;
    paint();
  }

  async function copy() {
    if (view.busy) return;
    const text = view.rendered.text;
    try {
      await globalThis.navigator.clipboard.writeText(text);
      view.note = { tone: 'ok', text: `Copied the prompt (${text.length} characters).` };
      view.exported = true;
    } catch (err) {
      view.note = { tone: 'bad', text: `Could not copy: ${err?.message || 'the clipboard is not available'}. You can still download the files.` };
    }
    paint();
  }

  async function save(kind) {
    if (view.busy) return;
    const sha = view.package.package_sha256;
    const isJson = kind === 'json';
    const filename = isJson ? jsonFilename(sha) : mdFilename(sha, view.rendered.agent);
    const query = `agent=${encodeURIComponent(view.rendered.agent)}${view.renderedRepoPath ? `&repo_path=${encodeURIComponent(view.renderedRepoPath)}` : ''}`;
    const path = isJson ? `/api/v2/handoff/download/${sha}.json` : `/api/v2/handoff/download/${sha}.md?${query}`;
    view.busy = true;
    paint();
    try {
      const res = await doFetch(url(path));
      if (!res.ok) throw new Error(await readError(res));
      const bytes = new Uint8Array(await res.arrayBuffer());
      const digest = await sha256Hex(bytes);
      const expected = isJson ? sha : view.rendered.text_sha256;
      if (digest !== null && digest !== expected) throw new Error('The file did not match its hash, so it was not saved.');
      await download(filename, bytes, isJson ? 'application/json' : 'text/markdown');
      view.note = { tone: 'ok', text: `Saved ${filename}.` };
      view.exported = true;
    } catch (err) {
      view.note = { tone: 'bad', text: `Could not download: ${err instanceof TypeError ? 'the server could not be reached.' : err.message}` };
    }
    view.busy = false;
    paint();
  }

  async function markOutcome() {
    try {
      const mod = await (ctx.importOutcome ? ctx.importOutcome() : import('./outcome.js'));
      const host = rootEl.querySelector ? rootEl.querySelector('[data-role="outcome"]') : null;
      if (typeof mod?.mount !== 'function' || !host) throw new Error('no outcome screen');
      view.outcomeNote = null;
      outcomeHandle = mod.mount(host, { ...ctx, package_sha256: view.package.package_sha256, agent: view.rendered.agent, paper_id: view.paperId }) || null;
    } catch {
      view.outcomeNote = 'Outcome tracking is not available yet.';
      paint();
    }
  }

  const actions = {
    generate,
    retry: generate,
    preview,
    copy,
    'download-json': () => save('json'),
    'download-md': () => save('md'),
    'mark-outcome': markOutcome,
    'back-target': () => { view.step = 'target'; paint(); },
    'to-export': () => { view.step = 'export'; paint(); },
    'back-preview': () => { view.step = 'preview'; paint(); },
  };

  const onClick = (event) => {
    const target = event.target && event.target.closest ? event.target.closest('[data-action]') : null;
    const run = target && actions[target.dataset.action];
    if (run) {
      event.preventDefault?.();
      run();
    }
  };

  const onEdit = (event) => {
    const el = event.target && event.target.closest ? event.target.closest('[data-field]') : event.target;
    const field = el && el.dataset ? el.dataset.field : null;
    if (field === 'agent' && isAgent(el.value)) {
      view.agent = el.value;
      picked = true;
    } else if (field === 'repo_path') {
      view.repoPath = String(el.value ?? '');
    }
  };

  rootEl.addEventListener('click', onClick);
  rootEl.addEventListener('change', onEdit);
  rootEl.addEventListener('input', onEdit);

  return {
    ready: agentReady,
    destroy() {
      destroyed = true;
      try {
        outcomeHandle?.destroy?.();
      } catch {
        // A failing outcome screen must not block leaving.
      }
      for (const [type, fn] of [['click', onClick], ['change', onEdit], ['input', onEdit]]) rootEl.removeEventListener?.(type, fn);
    },
  };
}
