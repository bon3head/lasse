// HTML rendering for the paper detail screen. Colors and spacing come from designTokens CSS variables.
import { cssVariables } from '../designTokens.js';
import { cloneUrl, filesUrl, safeHref } from './model.js';

export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const STYLE = `
.c4-detail { background: var(--color-page); color: var(--color-text); font-size: var(--font-body); padding: var(--space-md); min-height: 100vh; box-sizing: border-box; font-family: system-ui, sans-serif; }
.c4-detail > .c4-body { max-width: calc(var(--card-width) * 2); margin: 0 auto; }
.c4-detail h1 { font-size: var(--font-title); margin: var(--space-sm) 0; }
.c4-detail h2 { font-size: var(--font-body); margin: 0 0 var(--space-sm); }
.c4-detail section { background: var(--color-surface); border-radius: var(--card-radius); padding: var(--space-md); margin: var(--space-md) 0; overflow-wrap: anywhere; }
.c4-detail a { color: var(--color-accent); }
.c4-detail .muted { color: var(--color-textMuted); font-size: var(--font-small); }
.c4-detail .abstract { white-space: pre-wrap; margin: 0; }
.c4-detail ul { margin: 0; padding-left: var(--space-lg); }
.c4-detail .repo { border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); padding: var(--space-md); margin-bottom: var(--space-sm); }
.c4-detail .repo-name { font-weight: bold; }
.c4-detail .row { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; margin: var(--space-xs) 0; }
.c4-detail .chip, .c4-detail .badge { border-radius: var(--chip-radius); padding: var(--space-xs) var(--space-sm); font-size: var(--font-small); }
.c4-detail .chip.allow, .c4-detail .badge-allow { color: var(--chip-allow-fg); background: var(--chip-allow-bg); }
.c4-detail .chip.flag, .c4-detail .badge-flag { color: var(--chip-flag-fg); background: var(--chip-flag-bg); }
.c4-detail .chip.block, .c4-detail .badge-block { color: var(--chip-block-fg); background: var(--chip-block-bg); }
.c4-detail .badge { font-weight: bold; }
.c4-detail .no-code { color: var(--chip-nocode-fg); background: var(--chip-nocode-bg); border-radius: var(--chip-radius); padding: var(--space-sm); margin: 0; }
.c4-detail .notice { white-space: pre-wrap; font-family: inherit; font-size: var(--font-small); background: var(--chip-flag-bg); color: var(--chip-flag-fg); border-radius: var(--chip-radius); padding: var(--space-sm); margin: var(--space-sm) 0 0; }
.c4-detail button, .c4-detail .btn { font: inherit; background: var(--color-accent); color: var(--color-onAccent); border: 0; border-radius: var(--chip-radius); padding: var(--space-sm) var(--space-md); text-decoration: none; cursor: pointer; display: inline-block; }
.c4-detail .btn.secondary { background: var(--color-surface); color: var(--color-accent); border: var(--space-line) solid var(--color-accent); }
.c4-detail table { border-collapse: collapse; width: 100%; font-size: var(--font-small); }
.c4-detail th, .c4-detail td { text-align: left; padding: var(--space-xs) var(--space-sm) var(--space-xs) 0; vertical-align: top; }
.c4-detail .state-msg { text-align: center; padding: var(--space-lg); }
`;

function frame(state, inner) {
  const vars = Object.entries(cssVariables()).map(([k, v]) => `${k}:${v}`).join(';');
  return `<div class="c4-detail" data-screen="detail" data-state="${esc(state)}" style="${esc(vars)}"><style>${STYLE}</style><div class="c4-body">${inner}</div></div>`;
}

const BACK = '<p><a class="back" href="#/feed">&larr; Back to feed</a></p>';

export function renderLoading() {
  return frame('loading', `${BACK}<p class="state-msg" role="status">Loading paper&hellip;</p>`);
}

export function renderError(message) {
  return frame(
    'error',
    `${BACK}<div class="state-msg" role="alert"><p>Could not load this paper. ${esc(message)}</p><button type="button" data-action="retry">Retry</button></div>`,
  );
}

export function renderNotFound(paperId) {
  return frame('not-found', `${BACK}<p class="state-msg" role="alert">Paper ${esc(paperId)} was not found.</p>`);
}

export function renderDisabled() {
  return frame('disabled', '<p class="state-msg" role="status">The v2 paper detail screen is off.</p>');
}

function link(url, label) {
  const href = safeHref(url);
  return href ? `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : esc(label);
}

function renderRepo(card) {
  const repo = card.repo;
  const spdx = repo.spdx == null ? 'No license detected' : repo.spdx;
  const langs = repo.languages.length ? repo.languages.map(esc).join(', ') : 'No languages reported';
  const actions = card.showCodeActions
    ? `<div class="row code-actions"><button type="button" data-action="copy-clone" data-url="${esc(cloneUrl(repo))}">Copy clone URL</button>` +
      `<a class="btn secondary" data-action="open-files" href="${esc(filesUrl(repo))}" target="_blank" rel="noopener noreferrer">Open repo files</a></div>`
    : '';
  const notice = card.showNotice
    ? `<pre class="notice" data-clean-room-notice>${esc(card.clean_room_notice)}</pre>`
    : '';
  return (
    `<article class="repo" data-repo="${esc(repo.id)}" data-state="${esc(card.state)}">` +
    `<div class="row"><span class="repo-name">${esc(repo.id)}</span>` +
    `<span class="badge badge-${esc(card.state)}" data-badge="${esc(card.badge)}">${esc(card.badge)}</span>` +
    `<span class="chip ${esc(card.state)}" title="${esc(card.chip.tooltip)}">${esc(card.chip.label)}</span></div>` +
    `<div class="row muted"><span>License: ${esc(spdx)}</span><span>Stars: ${esc(repo.stars)}</span><span>Languages: ${langs}</span></div>` +
    `<div class="muted">Fetched ${esc(repo.fetched_at)}</div>${notice}${actions}</article>`
  );
}

export function renderDetail(view) {
  const p = view.paper;
  const links = view.links.length
    ? `<ul>${view.links.map((l) => `<li>${link(l.url, l.source)}</li>`).join('')}</ul>`
    : '<p class="muted">No links.</p>';
  const repos = view.noCode ? '<p class="no-code">No code linked</p>' : view.repos.map(renderRepo).join('');
  const prov = view.provenance.length
    ? `<table><thead><tr><th>Source</th><th>URL</th><th>Fetched at</th></tr></thead><tbody>${view.provenance
        .map((s) => `<tr><td>${esc(s.source)}</td><td>${esc(s.url)}</td><td>${esc(s.fetched_at)}</td></tr>`)
        .join('')}</tbody></table>`
    : '<p class="muted">No sources recorded.</p>';
  return frame(
    view.noCode ? 'empty' : 'normal',
    `${BACK}<header><h1>${esc(p.title)}</h1>` +
      `<div class="muted">${p.authors.map(esc).join(', ')}</div>` +
      `<div class="muted">${p.categories.map(esc).join(' &middot; ')} &middot; listed ${esc(p.listed_at)} &middot; ${esc(p.id)}</div></header>` +
      `<section data-section="abstract"><h2>Abstract</h2><p class="abstract">${esc(p.abstract)}</p></section>` +
      `<section data-section="links"><h2>Links</h2>${links}</section>` +
      `<section data-section="repos"><h2>Code</h2>${repos}</section>` +
      `<section data-section="provenance"><h2>Provenance</h2>${prov}</section>` +
      `<p><a class="btn" data-action="handoff" href="${esc(view.handoffHref)}">Generate handoff</a></p>`,
  );
}
