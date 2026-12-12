import fs from 'node:fs';
import {route} from './routing.mjs';
const {candidates,agenda,...meta}=JSON.parse(fs.readFileSync(0,'utf8'));
const eligible=[];
for (const row of candidates){
  const decision=route(row,[],meta.as_of);
  if(!decision.suggested_channel)continue;
  eligible.push({...row,...decision});
}
const renewals=eligible.filter(r=>r.reason_code==='renew').sort((a,b)=>Number(b.assigned_role==='Scott')-Number(a.assigned_role==='Scott'));
const urgent=eligible.filter(r=>r.reason_code!=='renew');
const slots=Math.max(16,urgent.filter(r=>r.amount>=10000 && r.reason_code==='thank').length);
const days={Scott:0,Courtney:0,Lisa:0};
const queue=[...urgent.slice(0,slots),...renewals,...urgent.slice(slots)].slice(0,20)
  .map((r,i)=>({...r,rank:i+1,suggested_day:['Tuesday','Wednesday','Thursday'][days[r.assigned_role]++%3]}));
const fixture={assigned_role:'Scott',amount:12000,reason_code:'thank',has_email:true,has_phone:true,
  has_address:true,history_complete:true,prior_email:false,intro_sent:false,do_not_contact:false,do_not_solicit:false};
const scenarios=[
  {label:'Major gift, no preference'},
  {label:'First verified email',preferred_channel:'email'},
  {label:'Scott already emailed',preferred_channel:'email',prior_email:true,intro_sent:true},
  {label:'No email history available',preferred_channel:'email',prior_email:null,history_complete:false,intro_sent:null},
  {label:'Explicitly prefers handwritten notes',preferred_channel:'handwritten_note',assigned_role:'Lisa',amount:150},
  {label:'Phone requested by donor',preferred_channel:'phone',assigned_role:'Lisa',amount:300},
  {label:'Phone restriction overrides preference',preferred_channel:'phone',blocked_channels:['phone']},
  {label:'Do not contact',do_not_contact:true},
  {label:'Do not solicit',do_not_solicit:true},
  {label:'First observed gift · welcome email',first_observed_gift:true,amount:75,assigned_role:'Lisa',sequence_consent:true},
  {label:'First gift · opted out',first_observed_gift:true,sequence_consent:false}
].map((x,i)=>{const r={...fixture,...x,constituent_id:'DEMO-'+(i+1)};return {...r,...route(r)}});
const write=(name,obj)=>fs.writeFileSync(new URL('v1/'+name+'.json',import.meta.url),JSON.stringify(obj,null,2)+'\n');
write('docket',{...meta,docket_date:'2026-12-12',docket:agenda.map(r=>({...r,...route(r,[],'2026-12-12')}))});
write('queue',{...meta,queue});
write('scenarios',{synthetic:true,scenarios});
console.log(meta.source_counts,queue.length,queue.map(x=>x.assigned_role+' '+x.reason_code));
