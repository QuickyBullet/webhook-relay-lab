// Run with Node.js 20+. Mock only the Sheets and Lock methods used by Code.gs.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const first=[['Week','Order','Line','USD'],['W49-2026','A12','L1',680]];
const second=[first[0],['W50-2026','B21','L1',450],['W50-2026','B21','L2',30],
  ['W50-2026','B22','L1',320],['W50-2026','B21','L2',30]];
const saved=[]; let rows=first,locked=false;
const sheet={getDataRange:()=>({getValues:()=>saved}),appendRow:r=>saved.push([...r])};
const book={getSheetByName:n=>n==='Import'?{getDataRange:()=>({getValues:()=>rows})}:saved.length?sheet:null,
  insertSheet:()=>sheet,toast:console.log};
const ctx={SpreadsheetApp:{getActiveSpreadsheet:()=>book,flush:()=>{}},
  LockService:{getDocumentLock:()=>({waitLock:()=>{assert(!locked);locked=true},releaseLock:()=>{locked=false}})}};
vm.runInNewContext(fs.readFileSync(__dirname+'/Code.gs','utf8'),ctx);
const run=ctx.saveWeeklySales;
run();rows=second;run();
assert.deepEqual(saved.slice(1).map(r=>r.slice(0,4)),[['W49-2026',1,1,680],['W50-2026',2,3,800]]);
const snapshot=JSON.stringify(saved);
run();rows=[first[0],...second.slice(1).reverse()];run();
for (const [change,pattern] of [
  [r=>r[0][3]='Value',/headers/],[r=>r[4][3]=32,/Conflicting/],
  [r=>r[1][3]=449,/Review/],[r=>{r[1][3]=449;r[3][3]=321},/Review/],
  [r=>r[1][0]='W49-2026',/one week/],[r=>r[1][3]='',/USD/],
  [r=>r[1][1]='',/IDs/],[r=>r[1][3]=0.005,/USD/]
]) {
  rows=structuredClone(second);change(rows);assert.throws(run,pattern);assert(!locked);
}
assert.equal(JSON.stringify(saved),snapshot);
assert.equal(ctx.summarize([first[0],['W49-2026','B21','L1',0]]).row[3],0);
assert.equal(ctx.summarize(second).repeats,1);
assert.equal(second.slice(1).reduce((n,r)=>n+r[3],0),830);
console.log('PASS: two weeks, one repeat, reordered input, eight rejected edits and a zero sale.');
