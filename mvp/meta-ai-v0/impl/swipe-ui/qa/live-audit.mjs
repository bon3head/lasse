// QA-4a/4b: load the live page in headless Chrome, screenshot it, and check
// token hex literals, rendered text contrast, and the license-filter contract.
// Usage: node qa/live-audit.mjs <page-url> <api-url> <user> <screenshot.png>
import { spawn } from 'node:child_process';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [pageUrl, api, user, shotPath] = process.argv.slice(2);
const root = new URL('..', import.meta.url).pathname;
const HEX = /#[0-9a-fA-F]{3,8}\b/g;

const hexOutsideTokens = ['index.html', ...readdirSync(join(root, 'src')).map((f) => join('src', f))]
  .filter((f) => !f.endsWith('designTokens.js'))
  .flatMap((f) => (readFileSync(join(root, f), 'utf8').match(HEX) || []).map((m) => `${f}: ${m}`));

const chrome = spawn(process.env.CHROME || 'google-chrome', ['--headless=new', '--no-sandbox', '--remote-debugging-port=9333',
  '--window-size=520,900', '--user-data-dir=/tmp/u4-audit-chrome', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function target() {
  for (let i = 0; i < 50; i += 1) {
    try {
      const list = await (await fetch('http://127.0.0.1:9333/json')).json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(200);
  }
  throw new Error('chrome did not start');
}

const ws = new WebSocket(await target());
await new Promise((r) => ws.addEventListener('open', r, { once: true }));
let nextId = 0;
const pending = new Map();
ws.addEventListener('message', (e) => {
  const msg = JSON.parse(e.data);
  if (pending.has(msg.id)) pending.get(msg.id)(msg.result);
});
const send = (method, params = {}) => new Promise((r) => {
  pending.set(++nextId, r);
  ws.send(JSON.stringify({ id: nextId, method, params }));
});
const evaluate = async (fn) => (await send('Runtime.evaluate', { expression: `(${fn})()`, returnByValue: true, awaitPromise: true })).result.value;

await send('Page.navigate', { url: `${pageUrl}?api=${encodeURIComponent(api)}&user=${encodeURIComponent(user)}` });
for (let i = 0; i < 100 && !(await evaluate(() => document.querySelector('.card') !== null)); i += 1) await sleep(200);

const page = await evaluate(() => {
  const rgb = (s) => (s.match(/[\d.]+/g) || []).map(Number);
  const lum = ([r, g, b]) => [r, g, b].map((v) => v / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((acc, v, i) => acc + v * [0.2126, 0.7152, 0.0722][i], 0);
  const background = (node) => {
    for (let n = node; n; n = n.parentElement) {
      const c = rgb(getComputedStyle(n).backgroundColor);
      if (c.length === 3 || c[3] > 0) return c.slice(0, 3);
    }
    return [255, 255, 255];
  };
  const text = [...document.querySelectorAll('body *')].filter((n) => {
    const s = getComputedStyle(n);
    const r = n.getBoundingClientRect();
    return s.visibility === 'visible' && r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight
      && [...n.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim());
  }).map((n) => {
    const a = lum(rgb(getComputedStyle(n).color));
    const b = lum(background(n));
    return { text: n.textContent.trim().slice(0, 40), ratio: +((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)).toFixed(2) };
  });
  const cards = [...document.querySelectorAll('.card')].map((n) => ({ id: n.dataset.id, noCodeFlag: n.querySelector('.chip.nocode') !== null,
    copyActions: n.querySelectorAll('button.copy').length, notice: n.querySelector('.notice') !== null }));
  return { text, cards, liveRegions: document.querySelectorAll('[aria-live]').length, status: document.getElementById('status').textContent };
});

const shot = await send('Page.captureScreenshot', { format: 'png' });
writeFileSync(shotPath, Buffer.from(shot.data, 'base64'));
ws.close();
chrome.kill();

const apiCards = (await (await fetch(`${api}/api/feed?user=${encodeURIComponent(user)}&seed=0`)).json()).cards;
const byId = new Map(apiCards.map((c) => [c.arxiv_id, c]));
const failIds = apiCards.filter((c) => c.code_status === 'LINKED' && (!c.license || c.license.state === 'block')).map((c) => c.arxiv_id);
const rendered = page.cards.map((c) => c.id);
const report = {
  page_url: pageUrl,
  api,
  user,
  status_line: page.status,
  hex_literals_outside_tokens: hexOutsideTokens,
  aria_live_regions: page.liveRegions,
  min_text_contrast: Math.min(...page.text.map((t) => t.ratio)),
  text_elements_checked: page.text.length,
  text_below_4_5: page.text.filter((t) => t.ratio < 4.5),
  api_cards: apiCards.length,
  api_fail_ids: failIds,
  rendered_ids: rendered,
  rendered_fail_ids: rendered.filter((id) => failIds.includes(id)),
  rendered_unknown_ids: rendered.filter((id) => !byId.has(id)),
  no_code_cards_missing_flag: page.cards.filter((c) => byId.get(c.id)?.code_status !== 'LINKED' && !c.noCodeFlag).map((c) => c.id),
  copy_action_violations: page.cards.filter((c) => (c.copyActions > 0) !== Boolean(byId.get(c.id)?.license?.code_actions_enabled)).map((c) => c.id),
  notice_violations: page.cards.filter((c) => c.notice !== Boolean(byId.get(c.id)?.license?.clean_room_notice_required)).map((c) => c.id),
  rendered_by_license: page.cards.reduce((acc, c) => {
    const key = byId.get(c.id)?.license?.state || 'no-code';
    acc[key] = (acc[key] || 0) + 1;
    return acc;
  }, {}),
  passing_api_cards_not_rendered: apiCards.filter((c) => !failIds.includes(c.arxiv_id) && !rendered.includes(c.arxiv_id)).map((c) => c.arxiv_id),
};
report.pass = report.hex_literals_outside_tokens.length === 0 && report.text_below_4_5.length === 0 && report.aria_live_regions === 1
  && report.rendered_ids.length > 0 && report.rendered_fail_ids.length === 0 && report.rendered_unknown_ids.length === 0
  && report.no_code_cards_missing_flag.length === 0 && report.copy_action_violations.length === 0
  && report.notice_violations.length === 0 && report.passing_api_cards_not_rendered.length === 0;
console.log(JSON.stringify(report, null, 2));
process.exitCode = report.pass ? 0 : 1;
