// HTML rendering for the saved library screen. Colors and spacing come from designTokens CSS variables.
import { cssVariables } from '../designTokens.js';
import { ORDERS, SORTS } from './model.js';

export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const STYLE = `
.c3-library { background: var(--color-page); color: var(--color-text); font-size: var(--font-body); padding: var(--space-md); min-height: 100vh; box-sizing: border-box; font-family: system-ui, sans-serif; }
.c3-library > .c3-body { max-width: calc(var(--card-width) * 2); margin: 0 auto; }
.c3-library h1 { font-size: var(--font-title); margin: var(--space-sm) 0; }
.c3-library a { color: var(--color-accent); }
.c3-library .muted { color: var(--color-textMuted); font-size: var(--font-small); }
.c3-library .controls { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; margin: var(--space-md) 0; }
.c3-library input, .c3-library select { font: inherit; background: var(--color-surface); color: var(--color-text); border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); padding: var(--space-sm); }
.c3-library input[type="search"] { flex: 1 1 12em; min-width: 0; }
.c3-library ul { list-style: none; margin: 0; padding: 0; }
.c3-library li.paper { background: var(--color-surface); border-radius: var(--card-radius); padding: var(--space-md); margin: var(--space-sm) 0; overflow-wrap: anywhere; }
.c3-library li.paper h2 { font-size: var(--font-body); margin: 0 0 var(--space-xs); }
.c3-library .abstract { margin: var(--space-sm) 0; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c3-library .row { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; margin-top: var(--space-sm); }
.c3-library button, .c3-library .btn { font: inherit; background: var(--color-accent); color: var(--color-onAccent); border: 0; border-radius: var(--chip-radius); padding: var(--space-sm) var(--space-md); text-decoration: none; cursor: pointer; display: inline-block; }
.c3-library button.secondary, .c3-library .btn.secondary { background: var(--color-surface); color: var(--color-accent); border: var(--space-line) solid var(--color-accent); }
.c3-library button[disabled] { opacity: 0.6; cursor: default; }
.c3-library .state-msg { text-align: center; padding: var(--space-lg); }
.c3-library .notice { background: var(--chip-block-bg); color: var(--chip-block-fg); border-radius: var(--chip-radius); padding: var(--space-sm); }
`;

function frame(state, inner) {
  const vars = Object.entries(cssVariables()).map(([k, v]) => `${k}:${v}`).join(';');
  return `<div class="c3-library" data-screen="library" data-state="${esc(state)}" style="${esc(vars)}"><style>${STYLE}</style><div class="c3-body">${inner}</div></div>`;
}

const HEADER = '<h1>Saved papers</h1>';
const FEED_LINK = '<p><a href="#/feed">Go to feed</a></p>';

export function renderLoading() {
  return frame('loading', `${HEADER}<p class="state-msg" role="status">Loading your library&hellip;</p>`);
}

export function renderError(message) {
  return frame(
    'error',
    `${HEADER}<div class="state-msg" role="alert"><p>Could not load your library. ${esc(message)}</p><button type="button" data-action="retry">Retry</button></div>`,
  );
}

export function renderDisabled() {
  return frame('disabled', '<p class="state-msg" role="status">The v2 saved library screen is off.</p>');
}

function options(list, selected) {
  return list.map((o) => `<option value="${esc(o.value)}"${o.value === selected ? ' selected' : ''}>${esc(o.label)}</option>`).join('');
}

function controls(query) {
  return '<div class="controls" role="search">'
    + `<input type="search" data-role="filter" aria-label="Filter saved papers" placeholder="Filter saved papers" value="${esc(query.q)}">`
    + `<select data-role="sort" aria-label="Sort by">${options(SORTS, query.sort)}</select>`
    + `<select data-role="order" aria-label="Order">${options(ORDERS, query.order)}</select>`
    + '</div>';
}

function renderItem(item, busy) {
  const authors = item.authors.length ? esc(item.authors.join(', ')) : 'Unknown authors';
  const id = esc(item.id);
  return `<li class="paper" data-paper-id="${id}">`
    + `<h2><a href="#/detail/${encodeURIComponent(item.id)}">${esc(item.title)}</a></h2>`
    + `<div class="muted">${authors}</div>`
    + `<p class="abstract">${esc(item.abstract)}</p>`
    + `<div class="muted">Saved ${esc(item.savedAt)} &middot; listed ${esc(item.listedAt)}</div>`
    + '<div class="row">'
    + `<button type="button" data-action="handoff" data-paper-id="${id}">Generate handoff</button>`
    + `<button type="button" class="secondary" data-action="unsave" data-paper-id="${id}"${busy ? ' disabled' : ''}>Unsave</button>`
    + '</div></li>';
}

export function renderLibrary(view, { busy = new Set(), notice = null } = {}) {
  const alert = notice ? `<p class="notice" role="alert" data-role="notice">${esc(notice)}</p>` : '';
  let body;
  if (view.state === 'empty') {
    body = `<div class="state-msg" role="status"><p>Nothing saved yet</p>${FEED_LINK}</div>`;
  } else if (view.state === 'no-match') {
    body = `<div class="state-msg" role="status"><p>No saved papers match &ldquo;${esc(view.query.q.trim())}&rdquo;.</p></div>`;
  } else {
    body = `<ul>${view.items.map((item) => renderItem(item, busy.has(item.id))).join('')}</ul>`;
  }
  const count = view.state === 'normal' ? `<p class="muted" data-role="count">${view.items.length} saved</p>` : '';
  return frame(view.state, `${HEADER}${controls(view.query)}${alert}${count}${body}`);
}
