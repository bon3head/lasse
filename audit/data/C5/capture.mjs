// C5 settings full-page screenshots at both viewports: normal (fixture run log), empty (no ingest runs: "Never run") and error (500 + Retry).
// Usage: node audit/data/C5/capture.mjs <screens-dir> <normal-url> <empty-url>
// normal and error use the API fault hooks through qa/capture.mjs (read-only). empty uses a real server whose LASSE_HOME has no
// run log, so its capture runs with no fault and is recorded as empty.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const { appendManifest, manifestEntry } = await import(resolve(here, '../../../mvp/meta-ai-v0/impl/swipe-ui/qa/capture.mjs'));
const { captureFull: capture } = await import(resolve(here, 'capture_full.mjs'));

const [outDir, normalUrl, emptyUrl] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const manifest = resolve(outDir, 'manifest.json');

for (const viewport of ['390x844', '1280x800']) {
  for (const state of ['normal', 'empty', 'error']) {
    const args = { url: state === 'empty' ? emptyUrl : normalUrl, screen: 'settings', state, viewport, out: resolve(outDir, `settings-${state}__${viewport}.png`), manifest };
    const png = await capture({ ...args, state: state === 'empty' ? 'normal' : state });
    writeFileSync(args.out, png);
    const sha256 = createHash('sha256').update(png).digest('hex');
    appendManifest(manifest, manifestEntry(args, sha256, manifest));
    writeFileSync(`${args.out}.b64`, png.toString('base64'));
    const sums = resolve(outDir, 'SHA256SUMS');
    const lines = existsSync(sums) ? readFileSync(sums, 'utf8').split('\n').filter(Boolean) : [];
    const name = basename(args.out);
    const next = [...lines.filter((l) => !l.endsWith(`  ${name}`)), `${sha256}  ${name}`].sort((a, b) => a.split('  ')[1].localeCompare(b.split('  ')[1]));
    writeFileSync(sums, `${next.join('\n')}\n`);
    console.log(`settings ${state} ${viewport} ${sha256}`);
  }
}
