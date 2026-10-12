// Applies each render-layer mutant to src/app.js, runs tests/license-card.test.mjs, restores app.js.
// A mutant is killed when the test run exits non-zero. Exit 0 only if every mutant is killed.
import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const appPath = `${root}src/app.js`;
const original = readFileSync(appPath, 'utf8');
const mutants = {
  'A1 drop the notice (app.js:46)': ["  if (view.notice) row.append(el('p', 'notice', view.notice));\n", ''],
  'A2 ungated copy button (app.js:40)': ['for (const action of view.copyActions) {',
    "for (const action of [{ label: 'Copy clone command', text: `git clone ${view.url}.git` }]) {"],
  'A3 blank FLAG notice (app.js:29)': ['const view = Feed.codeView(card);',
    "const view = { ...Feed.codeView(card), ...(card.license?.state === 'flag' && { notice: '' }) };"],
  'A3b whitespace FLAG notice (app.js:29)': ['const view = Feed.codeView(card);',
    "const view = { ...Feed.codeView(card), ...(card.license?.state === 'flag' && { notice: ' ' }) };"],
};

const run = () => spawnSync(process.execPath, ['--test', 'tests/license-card.test.mjs'], { cwd: root, encoding: 'utf8' });
const failing = (out) => out.split('\n').filter((l) => l.startsWith('not ok')).map((l) => l.replace(/^not ok \d+ - /, ''));

const results = {};
try {
  for (const [name, [from, to]] of Object.entries(mutants)) {
    if (!original.includes(from)) throw new Error(`${name}: target not found in app.js`);
    writeFileSync(appPath, original.replace(from, to));
    const r = run();
    results[name] = { exit: r.status, killed: r.status !== 0, failing_tests: failing(r.stdout) };
  }
} finally {
  writeFileSync(appPath, original);
}
const clean = run();
results['unmutated app.js'] = { exit: clean.status, failing_tests: failing(clean.stdout) };
console.log(JSON.stringify(results, null, 2));
process.exitCode = clean.status === 0 && Object.values(results).every((r) => r.killed !== false) ? 0 : 1;
