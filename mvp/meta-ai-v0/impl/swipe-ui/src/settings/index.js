// C5 settings screen. Router contract: mount(rootEl, ctx), ctx = {api2, userId, navigate(hash), flags}.
import { buildView, DELETE_WORD, draftFromSettings, exportCounts, exportFilename, settingsFromDraft, toggleSource } from './model.js';
import { renderDeleted, renderDisabled, renderError, renderLoading, renderNoProfile, renderSettings } from './render.js';

export { buildView, settingsFromDraft } from './model.js';

function browserDownload(filename, text) {
  const blob = new Blob([text], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function mount(rootEl, ctx = {}) {
  if (ctx.flags && ctx.flags.ui_v2 === false) {
    rootEl.innerHTML = renderDisabled();
    return { ready: Promise.resolve(), reload() { return Promise.resolve(); }, destroy() {} };
  }
  const doFetch = ctx.fetch || ((...args) => globalThis.fetch(...args));
  const download = ctx.download || browserDownload;
  const clock = ctx.now || (() => new Date());
  const base = String(ctx.api2 || '').replace(/\/+$/, '');
  const url = (path) => `${base}${path}`;
  let token = 0;
  let destroyed = false;
  let view = null;
  let draft = null;
  let ui = {};

  const alive = (mine) => !destroyed && mine === token;

  function paint() {
    if (!destroyed && view) rootEl.innerHTML = renderSettings(view, draft, ui);
  }

  async function load() {
    const mine = ++token;
    const show = (html) => {
      if (alive(mine)) rootEl.innerHTML = html;
    };
    view = null;
    ui = {};
    show(renderLoading());
    try {
      const [settingsRes, statusRes] = await Promise.all([doFetch(url('/api/v2/settings')), doFetch(url('/api/v2/ingest/status'))]);
      if (settingsRes.status === 404) return show(renderNoProfile());
      if (!settingsRes.ok) return show(renderError(`The server answered ${settingsRes.status}.`));
      if (!statusRes.ok) return show(renderError(`The server answered ${statusRes.status}.`));
      const loaded = buildView({ settings: await settingsRes.json(), status: await statusRes.json() }, clock());
      if (!alive(mine)) return undefined;
      view = loaded;
      draft = loaded.draft;
      paint();
      return undefined;
    } catch {
      return show(renderError('The server could not be reached.'));
    }
  }

  async function save() {
    if (ui.busy) return;
    const result = settingsFromDraft(draft);
    if (result.error) {
      ui = { ...ui, saveNote: { tone: 'bad', text: result.error } };
      return paint();
    }
    const mine = token;
    ui = { ...ui, busy: 'save', saveNote: null };
    paint();
    let note;
    try {
      const res = await doFetch(url('/api/v2/settings'), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(result.settings),
      });
      if (res.ok) {
        const saved = await res.json();
        if (!alive(mine)) return undefined;
        draft = draftFromSettings(saved);
        note = { tone: 'ok', text: 'Saved. Your next feed uses these settings.' };
      } else {
        let detail = `The server answered ${res.status}.`;
        try {
          const body = await res.json();
          if (body && typeof body.error === 'string') detail = body.error;
        } catch {
          // Keep the status-code message.
        }
        note = { tone: 'bad', text: `Could not save: ${detail}` };
      }
    } catch {
      note = { tone: 'bad', text: 'Could not save: the server could not be reached.' };
    }
    if (!alive(mine)) return undefined;
    ui = { ...ui, busy: null, saveNote: note };
    return paint();
  }

  async function exportData() {
    if (ui.busy) return;
    const mine = token;
    ui = { ...ui, busy: 'export', exportNote: null };
    paint();
    let note;
    try {
      const res = await doFetch(url('/api/v2/export'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (!res.ok) throw new Error(`status ${res.status}`);
      const text = await res.text();
      download(exportFilename(clock()), text);
      const counts = exportCounts(text);
      note = {
        tone: 'ok',
        text: counts
          ? `Exported ${counts.swipeEvents} swipe events, ${counts.feeds} feeds and ${counts.handoffOutcomes} handoff outcomes.`
          : 'Exported your data.',
      };
    } catch {
      note = { tone: 'bad', text: 'Could not export your data.' };
    }
    if (!alive(mine)) return undefined;
    ui = { ...ui, busy: null, exportNote: note };
    return paint();
  }

  async function deleteData() {
    if (ui.busy) return;
    if (ui.confirmText !== DELETE_WORD) {
      ui = { ...ui, deleteNote: { tone: 'bad', text: `Type ${DELETE_WORD} in capital letters to confirm.` } };
      return paint();
    }
    const mine = token;
    ui = { ...ui, busy: 'delete', deleteNote: null };
    paint();
    let note;
    try {
      const res = await doFetch(url('/api/v2/delete'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirm: DELETE_WORD }),
      });
      if (!res.ok) throw new Error(`status ${res.status}`);
      if (!alive(mine)) return undefined;
      view = null;
      rootEl.innerHTML = renderDeleted();
      return ctx.navigate?.('#/onboarding');
    } catch {
      note = { tone: 'bad', text: 'Could not delete your data. Nothing was changed.' };
    }
    if (!alive(mine)) return undefined;
    ui = { ...ui, busy: null, deleteNote: note };
    return paint();
  }

  const onClick = (event) => {
    const target = event.target && event.target.closest ? event.target.closest('[data-action]') : null;
    if (!target || !view) return;
    const action = target.dataset.action;
    if (action === 'save') save();
    else if (action === 'export') exportData();
    else if (action === 'delete') deleteData();
  };

  const onRetry = (event) => {
    const target = event.target && event.target.closest ? event.target.closest('[data-action]') : null;
    if (target && target.dataset.action === 'retry') {
      event.preventDefault?.();
      load();
    }
  };

  const onEdit = (event) => {
    if (!view) return;
    const el = event.target && event.target.closest ? event.target.closest('[data-field]') : event.target;
    const field = el && el.dataset ? el.dataset.field : null;
    if (!field) return;
    if (field === 'default_agent') draft = { ...draft, default_agent: el.value };
    else if (field === 'exploration_on') draft = { ...draft, exploration_on: el.checked === true };
    else if (field === 'feed_size') draft = { ...draft, feed_size: el.value };
    else if (field === 'source') draft = toggleSource(draft, el.dataset.source, el.checked === true);
    else if (field === 'confirm') ui = { ...ui, confirmText: el.value };
  };

  rootEl.addEventListener('click', onRetry);
  rootEl.addEventListener('click', onClick);
  rootEl.addEventListener('change', onEdit);
  rootEl.addEventListener('input', onEdit);

  return {
    ready: load(),
    reload: load,
    destroy() {
      destroyed = true;
      for (const [type, fn] of [['click', onRetry], ['click', onClick], ['change', onEdit], ['input', onEdit]]) rootEl.removeEventListener?.(type, fn);
    },
  };
}
