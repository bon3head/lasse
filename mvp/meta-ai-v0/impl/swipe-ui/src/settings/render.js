// HTML rendering for the settings screen. Colors and spacing come from designTokens CSS variables.
import { cssVariables } from '../designTokens.js';
import { AGENTS, DELETE_WORD, FEED_SIZE_MAX, FEED_SIZE_MIN, SOURCES, STALE_HOURS } from './model.js';

export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const STYLE = `
.c5-settings { background: var(--color-page); color: var(--color-text); font-size: var(--font-body); padding: var(--space-md); min-height: 100vh; box-sizing: border-box; font-family: system-ui, sans-serif; }
.c5-settings > .c5-body { max-width: calc(var(--card-width) * 1.5); margin: 0 auto; }
.c5-settings h1 { font-size: var(--font-title); margin: var(--space-sm) 0; }
.c5-settings h2 { font-size: var(--font-body); margin: 0 0 var(--space-sm); }
.c5-settings section { background: var(--color-surface); border-radius: var(--card-radius); padding: var(--space-md); margin: var(--space-md) 0; overflow-wrap: anywhere; }
.c5-settings a { color: var(--color-accent); }
.c5-settings .muted { color: var(--color-textMuted); font-size: var(--font-small); }
.c5-settings fieldset { border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); margin: var(--space-md) 0; padding: var(--space-sm) var(--space-md); }
.c5-settings legend { font-weight: bold; padding: 0 var(--space-xs); }
.c5-settings label { display: flex; align-items: center; gap: var(--space-sm); margin: var(--space-xs) 0; min-height: 32px; }
.c5-settings .field { display: block; margin: var(--space-md) 0; }
.c5-settings .field > span { display: block; font-weight: bold; margin-bottom: var(--space-xs); }
.c5-settings select, .c5-settings input[type="number"], .c5-settings input[type="text"] { font: inherit; padding: var(--space-sm); border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); background: var(--color-surface); color: var(--color-text); max-width: 100%; box-sizing: border-box; }
.c5-settings input[type="checkbox"] { width: 20px; height: 20px; }
.c5-settings button { font: inherit; background: var(--color-accent); color: var(--color-onAccent); border: 0; border-radius: var(--chip-radius); padding: var(--space-sm) var(--space-md); cursor: pointer; min-height: 40px; }
.c5-settings button.secondary { background: var(--color-surface); color: var(--color-accent); border: var(--space-line) solid var(--color-accent); }
.c5-settings button.danger { background: var(--chip-block-fg); color: var(--color-onAccent); }
.c5-settings button[disabled] { opacity: 0.6; cursor: default; }
.c5-settings .msg { margin: var(--space-sm) 0 0; padding: var(--space-sm); border-radius: var(--chip-radius); }
.c5-settings .msg.ok { color: var(--chip-allow-fg); background: var(--chip-allow-bg); }
.c5-settings .msg.warn { color: var(--chip-flag-fg); background: var(--chip-flag-bg); }
.c5-settings .msg.bad { color: var(--chip-block-fg); background: var(--chip-block-bg); }
.c5-settings .msg.never { color: var(--chip-nocode-fg); background: var(--chip-nocode-bg); font-weight: bold; }
.c5-settings table { border-collapse: collapse; width: 100%; font-size: var(--font-small); }
.c5-settings th { overflow-wrap: normal; }
.c5-settings th, .c5-settings td { text-align: left; padding: var(--space-xs) var(--space-sm) var(--space-xs) 0; vertical-align: top; }
.c5-settings .row { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; }
.c5-settings .state-msg { text-align: center; padding: var(--space-lg); }
`;

function frame(state, inner) {
  const vars = Object.entries(cssVariables()).map(([k, v]) => `${k}:${v}`).join(';');
  return `<div class="c5-settings" data-screen="settings" data-state="${esc(state)}" style="${esc(vars)}"><style>${STYLE}</style><div class="c5-body"><h1>Settings</h1>${inner}</div></div>`;
}

const BACK = '<p><a class="back" href="#/feed">&larr; Back to feed</a></p>';

export function renderLoading() {
  return frame('loading', `${BACK}<p class="state-msg" role="status">Loading settings&hellip;</p>`);
}

export function renderError(message) {
  return frame(
    'error',
    `${BACK}<div class="state-msg" role="alert"><p>Could not load your settings. ${esc(message)}</p><button type="button" data-action="retry">Retry</button></div>`,
  );
}

export function renderNoProfile() {
  return frame('no-profile', `${BACK}<p class="state-msg" role="status">There is no profile yet. <a href="#/onboarding">Finish onboarding</a> first.</p>`);
}

export function renderDisabled() {
  return frame('disabled', '<p class="state-msg" role="status">The v2 settings screen is off.</p>');
}

export function renderDeleted() {
  return frame('deleted', '<p class="state-msg" role="status">Your data was deleted. Papers and repos stay. <a href="#/onboarding">Start again</a></p>');
}

function message(note) {
  if (!note) return '';
  const role = note.tone === 'bad' ? 'alert' : 'status';
  return `<p class="msg ${esc(note.tone)}" role="${role}" data-message="${esc(note.tone)}">${esc(note.text)}</p>`;
}

function renderPreferences(draft, ui) {
  const agents = AGENTS.map(
    (a) => `<option value="${esc(a.value)}"${a.value === draft.default_agent ? ' selected' : ''}>${esc(a.label)}</option>`,
  ).join('');
  const sources = SOURCES.map(
    (s) => `<label><input type="checkbox" data-field="source" data-source="${esc(s.value)}"${draft.sources_on.includes(s.value) ? ' checked' : ''}> ${esc(s.label)}</label>`,
  ).join('');
  const none = draft.sources_on.length === 0 ? '<p class="msg warn" role="status">No source is on, so the feed will be empty.</p>' : '';
  return (
    '<section data-section="preferences"><h2>Feed preferences</h2>' +
    `<label class="field"><span>Default agent</span><select data-field="default_agent">${agents}</select></label>` +
    `<label><input type="checkbox" data-field="exploration_on"${draft.exploration_on ? ' checked' : ''}> Exploration: mix in papers outside my usual topics</label>` +
    `<label class="field"><span>Feed size</span><input type="number" inputmode="numeric" min="${FEED_SIZE_MIN}" max="${FEED_SIZE_MAX}" step="1" data-field="feed_size" value="${esc(draft.feed_size)}"></label>` +
    `<fieldset><legend>Sources</legend>${sources}${none}</fieldset>` +
    `<div class="row"><button type="button" data-action="save"${ui.busy === 'save' ? ' disabled' : ''}>Save settings</button></div>` +
    `${message(ui.saveNote)}</section>`
  );
}

function runCells(row) {
  if (row.never) return '<td colspan="2" data-ingest-state="never">Never run</td>';
  const bits = [`${esc(row.papersNew)} new, ${esc(row.papersDup)} already known`];
  if (row.requests !== undefined && row.requestCap !== undefined) bits.push(`${esc(row.requests)} of ${esc(row.requestCap)} requests`);
  if (row.stoppedByBudget) bits.push('stopped by its request budget');
  if (row.error) bits.push(`error: ${esc(row.error)}`);
  const when = `${esc(row.finishedAt)}${row.age ? ` (${esc(row.age)})` : ''}`;
  return `<td data-ingest-state="${row.error ? 'error' : 'ran'}">${when}</td><td>${bits.join('; ')}</td>`;
}

function renderIngest(view) {
  const banner = view.neverRun
    ? '<p class="msg never" role="status" data-ingest="never">Never run</p>'
    : view.stale
      ? `<p class="msg warn" role="status" data-ingest="stale">Stale: no ingest run has finished in the last ${STALE_HOURS} hours.</p>`
      : `<p class="msg ok" role="status" data-ingest="fresh">Up to date: an ingest run finished in the last ${STALE_HOURS} hours.</p>`;
  const rows = view.rows.map((r) => `<tr data-source="${esc(r.source)}"><th scope="row">${esc(r.label)}</th>${runCells(r)}</tr>`).join('');
  return (
    `<section data-section="ingest"><h2>Ingest status</h2>${banner}` +
    `<table><thead><tr><th>Source</th><th>Last finished run</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table></section>`
  );
}

function renderData(ui) {
  return (
    '<section data-section="data"><h2>Your data</h2>' +
    '<p class="muted">Export downloads your profile, swipes, feeds and handoff outcomes as one JSON file. Delete removes them from this device; papers and repos stay.</p>' +
    `<div class="row"><button type="button" class="secondary" data-action="export"${ui.busy === 'export' ? ' disabled' : ''}>Export my data</button></div>` +
    `${message(ui.exportNote)}` +
    `<label class="field"><span>Delete my data: type ${DELETE_WORD} to confirm</span><input type="text" autocomplete="off" data-field="confirm" value="${esc(ui.confirmText)}"></label>` +
    `<div class="row"><button type="button" class="danger" data-action="delete"${ui.busy === 'delete' ? ' disabled' : ''}>Delete my data</button></div>` +
    `${message(ui.deleteNote)}</section>`
  );
}

export function renderSettings(view, draft, ui = {}) {
  return frame(
    view.neverRun ? 'empty' : 'normal',
    `${BACK}${renderPreferences(draft, ui)}${renderIngest(view)}${renderData(ui)}`,
  );
}
