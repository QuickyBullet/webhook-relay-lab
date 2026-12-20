// Only run the bundled code from a trusted checkout.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const cp = require('node:child_process');
process.chdir(__dirname);
const live = JSON.parse(cp.execFileSync('python',['contacts.py','--demo'],{encoding:'utf8'}));
assert.deepEqual(live.http,[200,503,200]);
assert.equal(live.report.matched,310000);
assert.equal(live.report.held,70000);
assert.equal(live.report.repeats,100000);
const sample={form_ids:JSON.stringify(live.forms),crm_ids:JSON.stringify(live.crm)};
const workflow = require('./n8n.json');
const [,source,check]=workflow.nodes;
assert.equal(workflow.active,false);
assert.deepEqual(new Function(source.parameters.jsCode)(),[{json:sample}]);
const n8n = new Function('$input', check.parameters.jsCode);
const runners={
  Make:new Function('input',fs.readFileSync('make.js','utf8')),
  Zapier:new Function('inputData',fs.readFileSync('zapier.js','utf8')),
  n8n: data=>n8n({all:()=>[{json:data}]})[0].json
};
for(const [platform,run] of Object.entries(runners)){
  const out = run(sample);
  assert.deepEqual(out,{status:'REVIEW',matched:5,missing_in_crm:1,crm_only:1,
                         check_form_ids:'L06',check_crm_ids:'L07'});
  assert.equal(run({...sample,crm_ids:sample.form_ids}).status,'MATCH');
  assert.equal(run({form_ids:'["001"]',crm_ids:'["1"]'}).matched,0);
  for(const bad of ['[]','["x","x"]','[""]','[123]','oops','{}','[" a"]'])
    assert.throws(()=>run({...sample,crm_ids:bad}));
  console.log(platform,'local checks passed',JSON.stringify(out));
}
assert.throws(()=>n8n({all:()=>[]}));
console.log('Local CRM requests',live.http,'matched bookings in cents',live.report.matched);