// HTML for the onboarding screen. Colors and spacing come from designTokens CSS variables.
import { cssVariables } from '../designTokens.js';
import { MAX_SEEDS, MIN_SEEDS, canFinish, finishHint } from './model.js';

export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const STYLE = `
.c1-onboarding { background: var(--color-page); color: var(--color-text); font-size: var(--font-body); padding: var(--space-md); min-height: 100vh; box-sizing: border-box; font-family: system-ui, sans-serif; }
.c1-onboarding .c1-body { max-width: calc(var(--card-width) * 1.5); margin: 0 auto; }
.c1-onboarding h1 { font-size: var(--font-title); margin: var(--space-sm) 0; }
.c1-onboarding h2 { font-size: var(--font-body); margin: 0 0 var(--space-sm); }
.c1-onboarding section { background: var(--color-surface); border-radius: var(--card-radius); padding: var(--space-md); margin: var(--space-md) 0; }
.c1-onboarding a { color: var(--color-accent); }
.c1-onboarding .muted { color: var(--color-textMuted); font-size: var(--font-small); margin: 0; }
.c1-onboarding .chips { display: flex; flex-wrap: wrap; gap: var(--space-sm); }
.c1-onboarding button { font: inherit; min-height: 44px; padding: var(--space-sm) var(--space-md); border-radius: var(--chip-radius); border: var(--space-line) solid var(--color-accent); background: var(--color-surface); color: var(--color-accent); cursor: pointer; }
.c1-onboarding button[aria-pressed="true"], .c1-onboarding button.primary { background: var(--color-accent); color: var(--color-onAccent); }
.c1-onboarding button:disabled { background: var(--chip-nocode-bg); color: var(--chip-nocode-fg); border-color: var(--color-outline); cursor: not-allowed; }
.c1-onboarding button:focus-visible, .c1-onboarding input:focus-visible { outline: var(--space-xs) solid var(--color-accent); outline-offset: var(--space-xs); }
.c1-onboarding label { display: block; margin-bottom: var(--space-xs); }
.c1-onboarding input[type="search"] { font: inherit; box-sizing: border-box; width: 100%; min-height: 44px; padding: var(--space-sm); border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); background: var(--color-surface); color: var(--color-text); }
.c1-onboarding ul { list-style: none; margin: var(--space-sm) 0 0; padding: 0; }
.c1-onboarding li { display: flex; gap: var(--space-sm); align-items: center; justify-content: space-between; padding: var(--space-sm) 0; border-top: var(--space-line) solid var(--color-outline); }
.c1-onboarding li > div { min-width: 0; overflow-wrap: anywhere; }
.c1-onboarding .title { font-weight: bold; }
.c1-onboarding .footer { display: flex; flex-wrap: wrap; gap: var(--space-md); align-items: center; }
.c1-onboarding .banner { background: var(--chip-block-bg); color: var(--chip-block-fg); border-radius: var(--chip-radius); padding: var(--space-sm) var(--space-md); margin: var(--space-sm) 0; }
.c1-onboarding .state-msg { text-align: center; padding: var(--space-lg); background: var(--color-surface); border-radius: var(--card-radius); margin-top: var(--space-md); }
`;

function frame(state, inner) {
  const vars = Object.entries(cssVariables()).map(([k, v]) => `${k}:${v}`).join(';');
  return `<div class="c1-onboarding" data-screen="onboarding" data-state="${esc(state)}" style="${esc(vars)}"><style>${STYLE}</style><div class="c1-body"><h1>Welcome to Lassë</h1>${inner}</div></div>`;
}

export function renderLoading() {
  return frame('loading', '<p class="state-msg" role="status">Loading papers&hellip;</p>');
}

export function renderError(message) {
  return frame(
    'error',
    `<div class="state-msg" role="alert"><p>Could not load onboarding. ${esc(message)}</p><button type="button" data-action="retry">Retry</button></div>`,
  );
}

export function renderEmpty() {
  return frame(
    'empty',
    '<div class="state-msg" role="status"><p>No papers yet</p><p class="muted">Papers appear here once the poller has ingested some.</p><a href="#/settings">Open Settings</a></div>',
  );
}

function topicChips(view) {
  if (!view.topics.length) return '<p class="muted">No topics available yet.</p>';
  const picked = new Set(view.state.topics);
  return `<div class="chips">${view.topics
    .map((t) => `<button type="button" data-action="toggle-topic" data-topic="${esc(t)}" aria-pressed="${picked.has(t)}">${esc(t)}</button>`)
    .join('')}</div>`;
}

function resultRow(paper, view) {
  const picked = view.state.seeds.includes(paper.id);
  const full = !picked && view.state.seeds.length >= MAX_SEEDS;
  return `<li><div><span class="title">${esc(paper.title)}</span><p class="muted">${esc(paper.id)} &middot; ${esc((paper.categories || []).join(' '))}</p></div>`
    + `<button type="button" data-action="toggle-seed" data-id="${esc(paper.id)}" aria-pressed="${picked}"${full ? ' disabled' : ''}>${picked ? 'Remove' : 'Add'}</button></li>`;
}

function seedRow(id, view) {
  return `<li><div><span class="title">${esc(view.state.titles[id] || id)}</span><p class="muted">${esc(id)}</p></div>`
    + `<button type="button" data-action="remove-seed" data-id="${esc(id)}" aria-label="Remove ${esc(view.state.titles[id] || id)}">Remove</button></li>`;
}

export function renderReady(view) {
  const { state } = view;
  const ok = canFinish(state.seeds) && !view.submitting;
  const results = view.results.length
    ? `<ul aria-label="Search results">${view.results.map((p) => resultRow(p, view)).join('')}</ul>`
    : '<p class="muted">No matching papers.</p>';
  const seeds = state.seeds.length
    ? `<ul aria-label="Chosen seed papers">${state.seeds.map((id) => seedRow(id, view)).join('')}</ul>`
    : '<p class="muted">No seed papers yet.</p>';
  const banner = view.submitError
    ? `<div class="banner" role="alert">Could not save your profile. ${esc(view.submitError)} <button type="button" data-action="finish">Retry</button></div>`
    : '';
  return frame(
    'ready',
    `<p class="muted">Pick topics, then ${MIN_SEEDS} to ${MAX_SEEDS} seed papers you like. Your first feed starts from them.</p>`
      + `<section aria-labelledby="c1-topics-h"><h2 id="c1-topics-h">Topics</h2>${topicChips(view)}</section>`
      + '<section aria-labelledby="c1-seeds-h"><h2 id="c1-seeds-h">Seed papers</h2>'
      + `<label for="c1-search">Search papers by title or abstract</label><input id="c1-search" type="search" value="${esc(view.query)}" autocomplete="off">`
      + `${view.searching ? '<p class="muted" role="status">Searching&hellip;</p>' : ''}${view.searchError ? `<p class="banner" role="alert">${esc(view.searchError)}</p>` : ''}${results}</section>`
      + `<section aria-labelledby="c1-picked-h"><h2 id="c1-picked-h">Your seeds (${state.seeds.length} of ${MIN_SEEDS} to ${MAX_SEEDS})</h2>${seeds}</section>`
      + `${banner}<div class="footer"><button type="button" class="primary" data-action="finish" id="c1-finish"${ok ? '' : ' disabled'} aria-describedby="c1-hint">${view.submitting ? 'Saving&hellip;' : 'Finish'}</button>`
      + `<p class="muted" id="c1-hint" role="status">${esc(finishHint(state.seeds))}</p></div>`,
  );
}
