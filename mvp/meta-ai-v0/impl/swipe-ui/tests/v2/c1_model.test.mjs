// C1 pure-logic tests for onboarding/model.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  MAX_SEEDS, MIN_SEEDS, addSeed, buildPayload, canFinish, finishHint, initialState, removeSeed, searchPath, toggleSeed, toggleTopic,
} from '../../src/onboarding/model.js';

const ids = (n) => Array.from({ length: n }, (_, i) => `2401.0000${i + 1}`);
const paper = (id) => ({ id, title: `Paper ${id}` });

test('bounds are 3 and 5', () => {
  assert.equal(MIN_SEEDS, 3);
  assert.equal(MAX_SEEDS, 5);
});

test('canFinish is true only for 3 to 5 unique seeds', () => {
  const verdicts = [0, 1, 2, 3, 4, 5, 6, 7].map((n) => canFinish(ids(n)));
  assert.deepEqual(verdicts, [false, false, false, true, true, true, false, false]);
});

test('toy: 3 seeds lets the user finish, 0 seeds does not, 6 seeds does not', () => {
  assert.equal(canFinish(ids(3)), true);
  assert.equal(canFinish([]), false);
  assert.equal(canFinish(ids(6)), false);
});

test('canFinish rejects duplicates, blanks and non-arrays', () => {
  assert.equal(canFinish(['2401.00001', '2401.00001', '2401.00002']), false);
  assert.equal(canFinish(['2401.00001', '2401.00001', '2401.00002', '2401.00003']), false);
  assert.equal(canFinish(['2401.00001', '2401.00002', '']), false);
  assert.equal(canFinish(['2401.00001', '2401.00002', 3]), false);
  assert.equal(canFinish(undefined), false);
  assert.equal(canFinish(null), false);
  assert.equal(canFinish('2401.00001,2401.00002,2401.00003'), false);
});

test('addSeed stops at five and ignores repeats', () => {
  let state = initialState();
  for (const id of ids(5)) state = addSeed(state, paper(id));
  assert.equal(state.seeds.length, 5);
  assert.equal(addSeed(state, paper('2401.00099')), state);
  assert.equal(addSeed(state, paper('2401.00001')), state);
  assert.equal(state.titles['2401.00001'], 'Paper 2401.00001');
});

test('removeSeed and toggleSeed walk finish on and off', () => {
  let state = initialState();
  for (const id of ids(3)) state = toggleSeed(state, paper(id));
  assert.equal(canFinish(state.seeds), true);
  state = toggleSeed(state, paper('2401.00002'));
  assert.deepEqual(state.seeds, ['2401.00001', '2401.00003']);
  assert.equal(canFinish(state.seeds), false);
  assert.equal(removeSeed(state, 'nope'), state);
});

test('state helpers do not mutate their input', () => {
  const start = initialState();
  const next = addSeed(toggleTopic(start, 'cs.LG'), paper('2401.00001'));
  assert.deepEqual(start, { topics: [], seeds: [], titles: {} });
  assert.deepEqual(next.topics, ['cs.LG']);
  assert.deepEqual(toggleTopic(next, 'cs.LG').topics, []);
});

test('buildPayload matches the POST /api/v2/profile body', () => {
  let state = toggleTopic(initialState(), 'cs.LG');
  for (const id of ids(3)) state = addSeed(state, paper(id));
  assert.deepEqual(buildPayload(state), { topics: ['cs.LG'], seed_paper_ids: ids(3) });
});

test('searchPath encodes the query and topics', () => {
  assert.equal(searchPath('', []), '/api/v2/papers/search?q=');
  assert.equal(searchPath('a b&c', ['cs.LG', 'cs.CL']), '/api/v2/papers/search?q=a+b%26c&topics=cs.LG%2Ccs.CL');
});

test('finishHint counts what is missing', () => {
  assert.match(finishHint([]), /3 more seed papers/);
  assert.match(finishHint(ids(2)), /1 more seed paper to finish/);
  assert.match(finishHint(ids(6)), /Remove 1 seed paper;/);
  assert.match(finishHint(ids(3)), /3 seed papers picked/);
});
