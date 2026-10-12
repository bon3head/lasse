'use strict';

const { test, before } = require('node:test');
const { checks, setApi } = require('./run-tests.cjs');

before(async () => {
  globalThis.requestAnimationFrame = (cb) => {
    cb();
    return 0;
  };
  setApi(await import('../src/index.js'));
});

for (const { name, fn } of checks) {
  test(name, fn);
}
