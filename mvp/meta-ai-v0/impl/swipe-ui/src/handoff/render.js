// HTML rendering for the handoff screen. Colors and spacing come from designTokens CSS variables.
import { cssVariables } from '../designTokens.js';
import { AGENTS, STEPS, STEP_LABELS, agentLabel, jsonFilename, launchStrings, mdFilename, summarize } from './model.js';

export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

const STYLE = `
.d3-handoff { background: var(--color-page); color: var(--color-text); font-size: var(--font-body); padding: var(--space-md); min-height: 100vh; box-sizing: border-box; font-family: system-ui, sans-serif; }
.d3-handoff > .d3-body { max-width: calc(var(--card-width) * 1.5); margin: 0 auto; }
.d3-handoff h1 { font-size: var(--font-title); margin: var(--space-sm) 0; }
.d3-handoff h2 { font-size: var(--font-body); margin: 0 0 var(--space-sm); }
.d3-handoff section { background: var(--color-surface); border-radius: var(--card-radius); padding: var(--space-md); margin: var(--space-md) 0; overflow-wrap: anywhere; }
.d3-handoff a { color: var(--color-accent); }
.d3-handoff .muted { color: var(--color-textMuted); font-size: var(--font-small); }
.d3-handoff ol.steps { display: flex; flex-wrap: wrap; gap: var(--space-sm); list-style: none; padding: 0; margin: var(--space-sm) 0; }
.d3-handoff ol.steps li { padding: var(--space-xs) var(--space-sm); border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); font-size: var(--font-small); }
.d3-handoff ol.steps li[aria-current="step"] { background: var(--color-accent); color: var(--color-onAccent); border-color: var(--color-accent); font-weight: bold; }
.d3-handoff .field { display: block; margin: var(--space-md) 0; }
.d3-handoff .field > span { display: block; font-weight: bold; margin-bottom: var(--space-xs); }
.d3-handoff select, .d3-handoff input[type="text"], .d3-handoff textarea { font: inherit; padding: var(--space-sm); border: var(--space-line) solid var(--color-outline); border-radius: var(--chip-radius); background: var(--color-surface); color: var(--color-text); width: 100%; max-width: 100%; box-sizing: border-box; }
.d3-handoff textarea { font-family: ui-monospace, monospace; font-size: var(--font-small); resize: vertical; }
.d3-handoff button { font: inherit; background: var(--color-accent); color: var(--color-onAccent); border: 0; border-radius: var(--chip-radius); padding: var(--space-sm) var(--space-md); cursor: pointer; min-height: 40px; }
.d3-handoff button.secondary { background: var(--color-surface); color: var(--color-accent); border: var(--space-line) solid var(--color-accent); }
.d3-handoff button[disabled] { opacity: 0.6; cursor: default; }
.d3-handoff .row { display: flex; flex-wrap: wrap; gap: var(--space-sm); align-items: center; margin: var(--space-sm) 0; }
.d3-handoff .msg { margin: var(--space-sm) 0 0; padding: var(--space-sm); border-radius: var(--chip-radius); }
.d3-handoff .msg.ok { color: var(--chip-allow-fg); background: var(--chip-allow-bg); }
.d3-handoff .msg.bad { color: var(--chip-block-fg); background: var(--chip-block-bg); }
.d3-handoff code { display: block; background: var(--color-page); padding: var(--space-sm); border-radius: var(--chip-radius); font-size: var(--font-small); overflow-wrap: anywhere; }
.d3-handoff ul.launch { list-style: none; padding: 0; margin: var(--space-sm) 0; }
.d3-handoff ul.launch li { margin: var(--space-sm) 0; }
.d3-handoff .state-msg { text-align: center; padding: var(--space-lg); }
`;

function frame(state, inner) {
  const vars = Object.entries(cssVariables()).map(([k, v]) => `${k}:${v}`).join(';');
  return `<div class="d3-handoff" data-screen="handoff" data-state="${esc(state)}" style="${esc(vars)}"><style>${STYLE}</style><div class="d3-body"><h1>Hand off to a coding agent</h1>${inner}</div></div>`;
}

const back = (paperId) => `<p><a class="back" href="#/detail/${esc(encodeURIComponent(paperId || ''))}">&larr; Back to the paper</a></p>`;

function stepper(step) {
  const items = STEPS.map((s, i) => `<li${s === step ? ' aria-current="step"' : ''} data-step="${s}">${i + 1}. ${STEP_LABELS[s]}</li>`);
  return `<ol class="steps" aria-label="Handoff steps">${items.join('')}</ol>`;
}

export function renderOff() {
  return frame(
    'off',
    '<section data-message="off"><p class="state-msg" role="status"><strong>Handoff is off.</strong></p>'
      + '<p class="muted">The handoff flag is not turned on, so nothing was fetched.</p></section>'
      + '<p><a href="#/feed">Go to the feed</a></p>',
  );
}

export function renderLoading(label) {
  return frame('loading', `<p class="state-msg" role="status">${esc(label)}</p>`);
}

export function renderError(view, message) {
  return frame(
    'error',
    `${back(view.paperId)}${stepper('generate')}<section><div class="state-msg" role="alert"><p>${esc(message)}</p>`
      + '<button type="button" data-action="retry">Retry</button></div></section>',
  );
}

function generateStep(view) {
  return `<section><h2>Generate a handoff package</h2>
<p>Paper <strong>${esc(view.paperId)}</strong></p>
<p class="muted">This reads the paper's PDF and its repo files once and builds a package you can hand to a coding agent. Nothing is sent to an agent.</p>
<div class="row"><button type="button" data-action="generate">Generate handoff package</button></div></section>`;
}

function targetStep(view) {
  const options = AGENTS.map((a) => `<option value="${esc(a.value)}"${a.value === view.agent ? ' selected' : ''}>${esc(a.label)}</option>`).join('');
  const note = view.targetError
    ? `<p class="msg bad" role="alert" data-message="bad">${esc(view.targetError)}</p>`
    : '';
  return `<section><h2>Choose a target</h2>
<p class="muted">${esc(view.package.paper.title)} &middot; package ${esc(view.package.package_sha256.slice(0, 8))}</p>
<label class="field"><span>Agent</span><select data-field="agent" aria-label="Agent">${options}</select></label>
<label class="field"><span>Repo folder (optional)</span><input type="text" data-field="repo_path" aria-label="Repo folder" value="${esc(view.repoPath)}" placeholder="Leave empty for no repo" autocomplete="off"></label>
${note}
<div class="row"><button type="button" data-action="preview">Preview prompt</button></div></section>`;
}

function previewBlock(rendered, rows) {
  const s = summarize(rendered);
  const gaps = s.gaps.length ? ` Detection gaps: ${s.gaps.join(', ')}.` : '';
  return `<p class="muted" data-role="summary">${s.characters} characters, ${s.lines} lines, prompt ${esc(s.textSha8)}.${esc(gaps)}</p>
<textarea readonly rows="${rows}" aria-label="Prompt preview" data-role="preview">${esc(rendered.text)}</textarea>`;
}

function previewStep(view) {
  return `<section><h2>Preview</h2>${previewBlock(view.rendered, 14)}
<div class="row"><button type="button" class="secondary" data-action="back-target">Back</button><button type="button" data-action="to-export">Continue to export</button></div></section>`;
}

function launchList(view) {
  const items = launchStrings(view.rendered.agent, view.rendered.text, view.package.package_sha256);
  if (items.length === 0) return '<p class="muted" data-role="launch">Generic has no launch command. Use Copy or Download.</p>';
  const lis = items.map((i) => {
    if (i.kind === 'link') {
      return `<li data-launch="link"><a href="${esc(i.url)}">${esc(i.label)}</a> <span class="muted">(${i.length} characters)</span></li>`;
    }
    if (i.kind === 'note') return `<li data-launch="too-long" class="muted">${esc(i.label)}</li>`;
    return `<li data-launch="command"><span class="muted">${esc(i.label)}</span><code>${esc(i.text)}</code></li>`;
  });
  return `<ul class="launch" data-role="launch">${lis.join('')}</ul>`;
}

function exportStep(view) {
  const sha = view.package.package_sha256;
  const busy = view.busy ? ' disabled' : '';
  const note = view.note ? `<p class="msg ${view.note.tone}" role="${view.note.tone === 'bad' ? 'alert' : 'status'}" data-message="${view.note.tone}">${esc(view.note.text)}</p>` : '';
  const outcome = view.exported
    ? '<div class="row"><button type="button" class="secondary" data-action="mark-outcome">Mark outcome</button></div>'
      + `<div data-role="outcome">${view.outcomeNote ? `<p class="muted" role="status">${esc(view.outcomeNote)}</p>` : ''}</div>`
    : '';
  return `<section><h2>Export for ${esc(agentLabel(view.rendered.agent))}</h2>
<div class="row">
<button type="button" data-action="copy"${busy}>Copy prompt</button>
<button type="button" class="secondary" data-action="download-json" data-file="${esc(jsonFilename(sha))}"${busy}>Download .json</button>
<button type="button" class="secondary" data-action="download-md" data-file="${esc(mdFilename(sha, view.rendered.agent))}"${busy}>Download .md</button>
</div>
${note}
<h2>Launch</h2>${launchList(view)}
<h2>Prompt</h2>${previewBlock(view.rendered, 8)}
${outcome}
<div class="row"><button type="button" class="secondary" data-action="back-preview">Back</button></div></section>`;
}

export function renderScreen(view) {
  const body = { generate: generateStep, target: targetStep, preview: previewStep, export: exportStep }[view.step](view);
  return frame(view.step, `${back(view.paperId)}${stepper(view.step)}${body}`);
}
