import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {record,route} from './routing.mjs';
const load=k=>JSON.parse(fs.readFileSync(new URL('v1/'+k+'.json',import.meta.url)));
const {queue}=load('queue');
const {scenarios}=load('scenarios');
const first=scenarios[1];
test('one per ID, no PII, no prohibited or unavailable channels',()=>{
  assert.equal(new Set(queue.map(x=>x.constituent_id)).size,20);
  for(const r of queue){
    assert(!r.do_not_solicit && r.review_status==='pending_staff_review');
    assert(r.suggested_channel==='phone'?r.has_phone:r.suggested_channel==='email'&&r.has_email);
    assert(!['display_name','email','zip','phone','address'].some(k=>Object.hasOwn(r,k)));
    assert.notEqual(r.email_template,'scott_intro');
    assert.equal(route(r).suggested_channel,r.suggested_channel);
  }
});
test('first email without or with intro permanently blocks another intro',()=>{
  for(const intro_used of [false,true]){
    const e={date:'2026-12-08',kind:'sent',channel:'email',intro_used};
    const log=record(first,[],e);
    assert.equal(route(first,log,'2026-12-21').review_status,'hold');
    assert.equal(route(first,log,'2026-12-22').email_template,'no_intro');
    assert.throws(()=>record(first,log,{...e,date:'2026-12-22',intro_used:true}));
    assert.equal(route({...first,constituent_id:'another'},log).email_template,'scott_intro');
  }
});
test('unknown history, blocked preferences, verified channels and global stop',()=>{
  assert.equal(route(scenarios[3]).email_template,'no_intro');
  assert.equal(route(scenarios[4]).suggested_channel,'handwritten_note');
  assert.equal(route(scenarios[5]).suggested_channel,'phone');
  assert.equal(route(scenarios[6]).suggested_channel,null);
  assert.equal(route(first,record(first,[],{kind:'stop',date:'2026-12-08'})).suggested_channel,null);
  assert.equal(route({...first,has_email:false}).suggested_channel,null);
  assert.equal(route({...first,last_by_channel:{Email:'2025-01-01'}}).email_template,'no_intro');
});
test('docket preserves team assignments without treating marketing as personal',()=>{
 const {docket}=load('docket');
 assert.equal(new Set(docket.map(r=>r.constituent_id)).size,30);
 assert(docket.some(r=>r.last_campaign));
 for(const r of docket){
   assert.equal(r.assigned_role,r.owner);
   assert.equal(r.prior_email,null);
   if(r.channel==='Card')assert.equal(r.review_status,'hold');
 }
 assert(queue.filter(r=>r.reason_code==='card_failed').every(r=>r.assigned_role==='Lisa' && r.suggested_channel==='email'));
});
