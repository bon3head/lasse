// Pure helpers for the handoff screen (no DOM): agents, file names, launch strings, hashing.

export const AGENTS = Object.freeze([
  { value: 'generic', label: 'Generic (copy a plain prompt)' },
  { value: 'cursor', label: 'Cursor' },
  { value: 'claude_code', label: 'Claude Code' },
  { value: 'codex', label: 'Codex' },
]);

export const DEFAULT_AGENT = 'generic';
export const STEPS = Object.freeze(['generate', 'target', 'preview', 'export']);
export const STEP_LABELS = Object.freeze({ generate: 'Generate', target: 'Target', preview: 'Preview', export: 'Export' });

// ASSUMPTION (UNVERIFIED): the brief caps a Cursor link at 8,000 characters. No source in V0 confirms Cursor's real limit.
export const CURSOR_LINK_MAX = 8000;
export const TOO_LONG_NOTE = 'Too long for a link, use Copy';

export function isAgent(value) {
  return AGENTS.some((a) => a.value === value);
}

export function agentLabel(value) {
  return AGENTS.find((a) => a.value === value)?.label ?? value;
}

export function normalizeAgent(value) {
  return isAgent(value) ? value : DEFAULT_AGENT;
}

export function jsonFilename(packageSha256) {
  return `lasse_package_${packageSha256}.json`;
}

export function mdFilename(packageSha256, agent) {
  return `lasse_prompt_${packageSha256.slice(0, 8)}_${agent}.md`;
}

// The URL always carries the whole prompt, so an over-long prompt gets no link rather than a cut one.
export function cursorLink(text) {
  const url = 'cursor://anysphere.cursor-deeplink/prompt?text=' + encodeURIComponent(text);
  return url.length <= CURSOR_LINK_MAX ? { url, length: url.length } : { url: null, length: url.length };
}

export function launchStrings(agent, text, packageSha256) {
  const file = mdFilename(packageSha256, agent);
  if (agent === 'cursor') {
    const link = cursorLink(text);
    return [
      link.url ? { kind: 'link', label: 'Open in Cursor', url: link.url, length: link.length } : { kind: 'note', label: TOO_LONG_NOTE },
      { kind: 'command', label: 'Cursor CLI', text: `agent -p "$(cat ${file})"` },
    ];
  }
  if (agent === 'claude_code') return [{ kind: 'command', label: 'Claude Code CLI', text: `claude -p "$(cat ${file})"` }];
  if (agent === 'codex') return [{ kind: 'command', label: 'Codex CLI', text: `codex exec "$(cat ${file})"` }];
  return [];
}

export function textBytes(text) {
  return new TextEncoder().encode(text);
}

export async function sha256Hex(bytes) {
  const subtle = globalThis.crypto?.subtle;
  if (!subtle) return null;
  const digest = new Uint8Array(await subtle.digest('SHA-256', bytes));
  return [...digest].map((b) => b.toString(16).padStart(2, '0')).join('');
}

export function errorMessage(status, body) {
  if (body && typeof body.error === 'string' && body.error) return body.error;
  return `The server answered ${status}.`;
}

export function defaultAgentFrom(settings) {
  return normalizeAgent(settings && typeof settings === 'object' ? settings.default_agent : null);
}

export function summarize(rendered) {
  const text = rendered.text;
  return {
    characters: text.length,
    bytes: textBytes(text).length,
    lines: text.split('\n').length,
    textSha8: rendered.text_sha256.slice(0, 8),
    gaps: Array.isArray(rendered.detection?.gaps) ? rendered.detection.gaps : [],
  };
}
