/** A local product picker. Never sends a request or changes a real cart. */
'use strict';
function choose(variants, selectedId) {
  const available = variants.filter(v => v.available === true);
  if (!available.length) return {state: 'sold-out'};
  if (variants.some(v => typeof v.id !== 'string' || !v.id.trim()) ||
      new Set(variants.map(v => v.id)).size !== variants.length) {
    return {state: 'invalid-catalog'};
  }
  if (!selectedId && variants.length > 1) {
    return {state: 'choose', options: available.map(v => v.id)};
  }
  const target = selectedId || variants[0].id;
  if (!available.some(v => v.id === target)) return {state: 'unavailable'};
  return {state: 'ready', items: [{id: target, quantity: 1}]};
}

// Recheck the variant against current stock even after the picker opened.
function addOnce(post) {
  const pending = new Map();
  return function add(variants, selectedId) {
    const selection = choose(variants, selectedId);
    if (selection.state !== 'ready') return Promise.resolve(selection);
    const id = selection.items[0].id;
    if (!pending.has(id)) {
      const job = Promise.resolve().then(() => post({items: selection.items}))
        .finally(() => pending.delete(id));
      pending.set(id, job);
    }
    return pending.get(id);
  };
}
module.exports = {choose, addOnce};
if (require.main === module) {
  const sizes = [{id: '007', available: true}, {id: '008', available: false}];
  console.log(choose(sizes));
  console.log(choose(sizes, '008'));
  let requests = 0;
  const add = addOnce(async payload => {requests++; return payload;});
  Promise.all([add(sizes, '007'), add(sizes, '007')])
    .then(([payload]) => console.log(JSON.stringify({requests, payload})));
}
