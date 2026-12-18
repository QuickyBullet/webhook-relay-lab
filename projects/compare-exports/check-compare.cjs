'use strict';
// Run with node check-compare.cjs. All data is made up and stays in memory.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, 'Compare-Exports.html'), 'utf8').split('<script>')[1].split('</script>')[0];
const {parseCsv, compareCsv, exportCsv} = vm.runInNewContext(
  source.split('const $=id=>')[0] + '\n;({parseCsv, compareCsv, exportCsv})', Object.create(null)
);
const diff = (left, right, key, field) =>
  compareCsv(parseCsv(left), parseCsv(right), key, field);
function find(rows, id, status) {
  const hits = rows.filter(r => r.id === id);
  assert.ok(hits.length, 'Missing ID: ' + id);
  for (const row of hits) assert.equal(row.status, status, 'Status for ' + id);
  return hits[0];
}

const sales = diff('\uFEFForder,total\r\nA,10.00\r\nB,45.00\r\nC,30.00\r\n',
  'total,order\n30.00,C\n12.00,A\n40.00,D', 'order', 'total');
assert.equal(sales.length, 4);
const a = find(sales, 'A', 'Changed');
assert.deepEqual([a.before, a.after], ['10.00', '12.00']);
assert.deepEqual([String(a.sourceBefore), String(a.sourceAfter)], ['2', '3']);
find(sales, 'B', 'Missing');
find(sales, 'C', 'Unchanged');
find(sales, 'D', 'Added');

const stock = diff('sku,qty\n0074,4\n74,9\nX,1\nX,2\nY,3\n,4',
  'sku,qty\n74,9\n0074,0\nX,1\nY,4\nY,5\n,9', 'sku', 'qty');
assert.equal(find(stock, '0074', 'Changed').after, '0');
find(stock, '74', 'Unchanged');
for (const id of ['X','Y','']) assert.ok(find(stock, id, 'Review').reason);
assert.equal(find(stock, 'X', 'Review').sourceBefore, '4,5');
assert.equal(find(stock, 'Y', 'Review').sourceAfter, '5,6');
assert.equal(stock.filter(r => r.id === '').length, 2, 'Never match blank IDs');

const contacts = diff('id,email\n1,shared@example.org\n2,shared@example.org',
  'id,email\n1,shared@example.org\n2,new@example.org', 'id', 'email');
find(contacts, '1', 'Unchanged');
find(contacts, '2', 'Changed');

const escaped = diff('id,note\n1,"Doe, ""Sam"""\n2,=1+2',
  'id,note\n1,"new\nline"\n2,@SUM(A1)\n+3,-2+3', 'id', 'note');
const note = find(escaped, '1', 'Changed');
assert.deepEqual([note.before, note.after], ['Doe, "Sam"', 'new\nline']);
const output = parseCsv(exportCsv(escaped));
const fields = output.rows.flat();
assert.ok(fields.includes(note.before) && fields.includes(note.after));
assert.ok(fields.every(s => !/^\s*[=+@-]/.test(s)), 'Unsafe spreadsheet cell');
for (const bad of ['id,id\n1,2', 'id,\n1,x', 'id,x\n1,"oops', 'id,x\n1,2,3']) {
  assert.throws(() => parseCsv(bad));
}
assert.throws(() => diff('id,x\n1,a', 'id,y\n1,a', 'id', 'x'));
assert.throws(() => diff('id,x\n1,a', 'id,x\n1,a', 'id', 'id'));
const wide = Array.from({length: 50}, (_, i) => 'col' + i).join(',');
assert.equal(parseCsv(wide).headers.length, 50);
assert.throws(() => parseCsv(wide + ',extra'));

const big = 'id,value\n' + Array.from({length: 50000}, (_, i) => i + ',ok').join('\n');
const many = diff(big, big.replace('49999,ok','49999,changed'), 'id', 'value');
assert.equal(many.length, 50000);
assert.equal(many.filter(x => x.status === 'Unchanged').length, 49999);
find(many, '49999', 'Changed');
assert.throws(() => parseCsv(big + '\n50000,extra'));
console.log('Passed sales, inventory, CRM, duplicate and blank IDs, CSV quoting and export safety.');
console.log('Two 50,000-row files: 49,999 unchanged, one changed.');
// Exercise the controls in a minimal DOM test double. No browser or network needed.
class Control {
  constructor(){this.children=[];this.dataset={};this.files=[];this._value='';this.selectedIndex=0}
  get value(){return this.options?.[this.selectedIndex]?.value ?? this._value}
  set value(v){this._value=v}
  append(item){this.children.push(item)}
  add(opt){(this.options??=[]).push(opt)}
  replaceChildren(){this.children=[];this.options=[];this.selectedIndex=0}
  insertRow(){const e=new Control();this.append(e);return e}
  insertCell(){return this.insertRow()}
  setAttribute(k,v){this[k]=v}
  click(){this.onclick?.()}
}
const doc=fs.readFileSync(path.join(__dirname,'Compare-Exports.html'),'utf8');
const all=new Map(Array.from(doc.split('<script>')[0].matchAll(/\bid="([^"]+)"/g),m=>[m[1],new Control()]));
const get=id=>all.get(id);
let saved;
vm.runInNewContext(source,{
 document:{getElementById:get,createElement:()=>new Control()},
 Option:class {constructor(label,value){this.value=value}},
 TextDecoder,Blob,URL:{createObjectURL(b){saved=b;return 'blob:test'},revokeObjectURL(){}},setTimeout:cb=>cb()
});
const rowValues=()=>get('results').children.map(r=>r.children.map(c=>c.textContent));
assert.equal(rowValues().length,5);
assert.equal(rowValues().find(r=>r[1]==='0074')[3],'0');
get('sales').click();
assert.equal(rowValues().find(r=>r[1]==='A-22')[0],'Review');
get('crm').click();
assert.equal(rowValues().find(r=>r[1]==='Jamie')[0],'Missing');
get('stress').click();
assert.equal(rowValues().length,60);
assert.deepEqual(rowValues()[0].slice(0,4),['Changed','SKU-50000','4','9']);
get('next').click();
assert.match(get('range').textContent,/61.120/);
get('metrics').children[1].click();
assert.equal(rowValues().length,1);
get('download').click();
const file=s=>({size:s.length,arrayBuffer:async()=>Buffer.from(s)});
(async()=>{
  const output=parseCsv(await saved.text());
  assert.equal(output.rows.length,1);
  assert.equal(output.rows[0][1],'SKU-50000');
  get('before').files=[file('order,total\n1,10\n2,50')];
  get('after').files=[file('total,order\n10,1\n60,2')];
  await get('after').onchange();
  get('run').click();
  assert.equal(rowValues()[0][0],'Changed');
  get('search').value='60';get('search').oninput();
  assert.equal(rowValues().length,1);
  get('clear').click();
  assert.equal(rowValues().length,0);
  assert.equal(get('search').value,'');
  assert.equal(get('report').hidden,true);
  console.log('Controls passed. Checked samples, sorting, filtering, CSV download, paging, file loads and reset.');
})().catch(e=>{console.error(e);process.exitCode=1});
