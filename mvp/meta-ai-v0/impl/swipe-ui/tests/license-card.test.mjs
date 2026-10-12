// License payloads are license_gate.summarize_for_card(resolve_license(...)) output for GPL-3.0, MIT and no license.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Feed } from '../src/feed.js';

const FLAG = {
  spdx_id: 'GPL-3.0', license_name: 'GNU General Public License v3.0', state: 'flag',
  chip: { label: 'Copyleft — use with care', tone: 'warning', icon: 'warning',
    tooltip: 'Copyleft license — do not copy into proprietary code. Dependency or clean-room only.' },
  code_actions: [], code_actions_enabled: false, clean_room_notice_required: true,
};
const ALLOW = {
  spdx_id: 'MIT', license_name: 'MIT License', state: 'allow',
  chip: { label: 'Permissive license', tone: 'positive', icon: 'check_circle',
    tooltip: 'MIT / Apache-2.0 style license — borrow and adapt with attribution.' },
  code_actions: ['copy_code', 'borrow_adapt', 'download_zip', 'open_raw_file', 'copy_snippet'],
  code_actions_enabled: true, clean_room_notice_required: false,
};
const BLOCK = {
  spdx_id: 'NOASSERTION', license_name: '', state: 'block',
  chip: { label: 'No license — all rights reserved', tone: 'critical', icon: 'block',
    tooltip: 'No license detected. Public visibility is not permission — code actions are disabled.' },
  code_actions: [], code_actions_enabled: false, clean_room_notice_required: false,
};

const card = (arxiv_id, code) => ({
  arxiv_id, title: `Paper ${arxiv_id}`, abstract: '', authors: [], categories: ['cs.LG'], source: 'arxiv',
  abs_url: `https://arxiv.org/abs/${arxiv_id}`, code_status: 'UNRESOLVED', code_url: '', repo: '', license: null, ...code,
});
const linked = (arxiv_id, license) =>
  card(arxiv_id, { code_status: 'LINKED', code_url: `https://github.com/o/${arxiv_id}`, repo: `o/${arxiv_id}`, license });

test('FLAG card: copyleft chip, clean-room notice, no copy actions', () => {
  const [deckCard] = Feed.toDeckCards([linked('2610.00001', FLAG)]);
  const view = Feed.codeView(deckCard);
  assert.deepEqual(view.chip, { label: 'Copyleft — use with care', state: 'flag' });
  assert.match(view.notice, /Clean-room only/);
  assert.match(view.notice, /GNU General Public License v3\.0/);
  assert.deepEqual(view.copyActions, []);
  assert.equal(view.noCodeFlag, null);
});

test('ALLOW card: permissive chip, copy action, no notice', () => {
  const view = Feed.codeView(linked('2610.00002', ALLOW));
  assert.equal(view.chip.label, 'Permissive license');
  assert.equal(view.notice, null);
  assert.deepEqual(view.copyActions.map((a) => a.text), ['git clone https://github.com/o/2610.00002.git']);
});

test('copy actions follow code_actions_enabled, not the license state', () => {
  const view = Feed.codeView(linked('2610.00003', { ...ALLOW, code_actions: [], code_actions_enabled: false }));
  assert.deepEqual(view.copyActions, []);
});

test('BLOCK and license-less LINKED cards are filtered; FLAG, ALLOW and no-code cards pass', () => {
  const ids = Feed.toDeckCards([
    linked('2610.00004', BLOCK),
    linked('2610.00005', null),
    linked('2610.00006', FLAG),
    linked('2610.00007', ALLOW),
    card('2610.00008', { code_status: 'NO_CODE' }),
    card('2610.00009'),
  ]).map((c) => c.id);
  assert.deepEqual(ids, ['2610.00006', '2610.00007', '2610.00008', '2610.00009']);
});

test('cards without a code artifact carry the no-code flag and nothing else', () => {
  for (const status of ['NO_CODE', 'UNRESOLVED']) {
    const view = Feed.codeView(card('2610.00010', { code_status: status }));
    assert.equal(view.noCodeFlag, 'No code linked');
    assert.equal(view.chip, null);
    assert.equal(view.notice, null);
    assert.deepEqual(view.copyActions, []);
  }
});
