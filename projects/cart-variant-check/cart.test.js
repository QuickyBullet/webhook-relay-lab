'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {choose, addOnce} = require('./cart.js');
const sizes = [{id:'007', available:true}, {id:'008', available:false}];

test('multiple sizes never default to the first', () => {
  assert.deepEqual(choose(sizes), {state:'choose', options:['007']});
});
test('one variant can go straight to cart', () => {
  assert.deepEqual(choose([sizes[0]]).items, [{id:'007', quantity:1}]);
});
test('unknown or sold-out choice cannot be substituted', () => {
  for (const id of ['7','008','999']) assert.equal(choose(sizes,id).state,'unavailable');
});
test('stock changes while picker is open', async () => {
  const add = addOnce(() => assert.fail('no request expected'));
  assert.equal((await add([{id:'007',available:false}], '007')).state, 'sold-out');
});
test('duplicate product identifiers', () => {
  assert.equal(choose([sizes[0],sizes[0]],'007').state,'invalid-catalog');
});
test('duplicate clicks coalesce but distinct sizes do not', async () => {
  const all = sizes.map(v => ({...v,available:true}));
  const calls = [];
  const add = addOnce(p => calls.push(p.items[0].id));
  await Promise.all([add(all,'007'),add(all,'007'),add(all,'008')]);
  assert.deepEqual(calls,['007','008']);
});
test('failure releases the pending request', async () => {
  let tries = 0;
  const add = addOnce(() => {if (++tries === 1) throw Error('offline'); return 'ok';});
  await assert.rejects(add(sizes,'007'),/offline/);
  assert.equal(await add(sizes,'007'),'ok');
});
