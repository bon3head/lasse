// D3 screenshots from a real running app: the real handoff/index.js (harness.html) against a real api_v2 with fake fetchers.
// Usage: node audit/data/D3/capture_d3.mjs <screens-dir> <page-url-base> <api2-url>
// Uses qa/capture.mjs (C1, read-only). The bad-path Target screen is an error the user caused with a normal server, so it is
// captured with no injected fault and recorded as state "error".
import { createHash } from 'node:crypto';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const shared = await import(resolve(here, '../../../mvp/meta-ai-v0/impl/swipe-ui/qa/capture.mjs'));
const { appendManifest, capture, manifestEntry } = shared;

const [outDir, pageBase, api2] = process.argv.slice(2);
const REPO = 'impl/handoff/tests/fixtures/repos/py_uv_pytest';
const SPECS = [
  { screen: 'handoff-generate', state: 'empty', fault: 'empty', run: '' },
  { screen: 'handoff-generate', state: 'error', fault: 'error', run: 'generate' },
  { screen: 'handoff-target', state: 'normal', run: 'generate,agent:claude_code' },
  { screen: 'handoff-target', state: 'error', fault: null, run: `generate,agent:claude_code,repo:/no/such/dir,preview` },
  { screen: 'handoff-preview', state: 'normal', run: `generate,agent:claude_code,repo:${REPO},preview` },
  { screen: 'handoff-export', state: 'normal', run: `generate,agent:claude_code,repo:${REPO},preview,to-export` },
];
const VIEWPORTS = ['390x844', '1280x800'];

rmSync(outDir, { recursive: true, force: true });
mkdirSync(outDir, { recursive: true });
const manifest = resolve(outDir, 'manifest.json');
const sums = [];
for (const spec of SPECS) {
  for (const viewport of VIEWPORTS) {
    const name = `${spec.screen}-${spec.state}__${viewport}.png`;
    const out = resolve(outDir, name);
    const url = `${pageBase}?api2=${encodeURIComponent(api2)}&do=${encodeURIComponent(spec.run)}`;
    const args = { url, screen: spec.screen, state: spec.fault === null ? 'normal' : spec.state, viewport, out, manifest };
    const png = await capture(args);
    writeFileSync(out, png);
    writeFileSync(`${out}.b64`, png.toString('base64'));
    const sha256 = createHash('sha256').update(png).digest('hex');
    appendManifest(manifest, manifestEntry({ ...args, state: spec.state }, sha256, manifest));
    sums.push(`${sha256}  ${basename(out)}`);
    console.log(spec.screen, spec.state, viewport, sha256);
  }
}
writeFileSync(resolve(outDir, 'SHA256SUMS'), `${sums.sort((a, b) => a.split('  ')[1].localeCompare(b.split('  ')[1])).join('\n')}\n`);
