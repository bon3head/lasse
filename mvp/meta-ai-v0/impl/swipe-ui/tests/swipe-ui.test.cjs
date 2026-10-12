'use strict';

const { test, before } = require('node:test');
const { checks, loadApi } = require('./run-tests.cjs');

before(async () => {
  await loadApi();
});

for (const { name, fn } of checks) {
  test(name, fn);
}
