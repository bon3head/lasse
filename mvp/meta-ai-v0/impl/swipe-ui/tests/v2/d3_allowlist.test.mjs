// D3 allow-list scan: src/handoff/* may hold only the brief's launch strings. Its toy plants extra strings in a temp copy.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cpSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const HANDOFF_DIR = new URL('../../src/handoff/', import.meta.url).pathname;

// The brief's strings, exactly as they appear in source.
const ALLOWED = [
  'cursor://anysphere.cursor-deeplink/prompt?text=',
  'agent -p "$(cat ${file})"',
  'claude -p "$(cat ${file})"',
  'codex exec "$(cat ${file})"',
];
const SCHEME = /[a-z][a-z0-9+.-]*:\/\//gi;
const SHELL_SUBST = /\$\(cat\b/g;
const CLI = /(^|[^\w.-])(agent|claude|codex|cursor|aider|gemini|copilot|windsurf|goose|amp|opencode|cline)\s+(-{1,2}\w|exec\b|run\b|chat\b|ask\b|login\b)/gi;

export function scanText(text) {
  let rest = text;
  for (const allowed of ALLOWED) rest = rest.split(allowed).join('');
  const found = [];
  for (const [label, re] of [['url scheme', SCHEME], ['shell substitution', SHELL_SUBST], ['agent cli', CLI]]) {
    for (const m of rest.matchAll(re)) found.push(`${label}: ${m[0].trim()}`);
  }
  return found;
}

export function scanDir(dir) {
  const out = [];
  for (const name of readdirSync(dir).sort()) {
    for (const hit of scanText(readFileSync(join(dir, name), 'utf8'))) out.push(`${name}: ${hit}`);
  }
  return out;
}

test('every file in src/handoff/ holds only the allowed deep link and CLI strings', () => {
  assert.ok(readdirSync(HANDOFF_DIR).length >= 3);
  assert.deepEqual(scanDir(HANDOFF_DIR), []);
});

test('each allowed string is present exactly once, so the scan is checking real code', () => {
  const all = readdirSync(HANDOFF_DIR).map((n) => readFileSync(join(HANDOFF_DIR, n), 'utf8')).join('\n');
  for (const allowed of ALLOWED) assert.equal(all.split(allowed).length - 1, 1, allowed);
});

test('toy: planted deep links and CLI strings in a temp copy FAIL the scan, the clean copy PASSES', () => {
  const copy = mkdtempSync(join(tmpdir(), 'd3-allow-'));
  cpSync(HANDOFF_DIR, copy, { recursive: true });
  assert.deepEqual(scanDir(copy), []);
  const plants = {
    'vscode link': "const a = 'vscode://file/home/me/project';",
    'windsurf link': "const a = `windsurf://prompt?text=${t}`;",
    'web url': "const a = 'https://example.com/hook';",
    'aider cli': "const c = 'aider --message \"hi\"';",
    'gemini cli': 'const c = `gemini -p "${prompt}"`;',
    'altered claude flag': 'const c = `claude --print "$(cat ${file})"`;',
    'altered codex form': 'const c = `codex "$(cat ${file})"`;',
    'second cat substitution': 'const c = `echo "$(cat notes.md)"`;',
    'cursor cli with another verb': "const c = 'cursor chat';",
  };
  for (const [label, line] of Object.entries(plants)) {
    const planted = join(copy, 'planted.js');
    writeFileSync(planted, `${line}\n`);
    assert.notDeepEqual(scanDir(copy), [], `${label} must FAIL the scan`);
  }
  writeFileSync(join(copy, 'planted.js'), "const harmless = 'Generate, then pick an agent and a repo';\n");
  assert.deepEqual(scanDir(copy), []);
});
