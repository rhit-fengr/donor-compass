// Same module runs in the offline Docket build and the frontend reference page.
export function proposal(row,event,summary){
  const core={id:row.constituent_id,date:event.date,owner:row.assigned_role};
  const action={...core,channel:event.channel,outcome:event.outcome,summary};
  const changes=[{target:"Raiser’s Edge action",value:action}];
  if(event.channel==='email')changes.push({target:'Staff email history',value:{...core,introduction:event.intro_used,template:event.template}});
  if(event.welcome)changes.push({target:'Mailchimp · new donor journey',value:{...core,sequence:'welcome-v1',start:'after welcome email',permission_checked:true}});
  return changes;
}

export function approve(state,key,summary){
  const p=state.pending[key];
  if(!p || state.receipts[key] || !summary.trim())throw Error('Missing, empty or already processed proposal.');
  const restricted=state.events.some(e=>e.constituent_id===p.row.constituent_id && ['stop','no_solicit'].includes(e.kind));
  if(restricted && p.event.welcome)throw Error('New restriction. Reject this enrollment and reconcile.');
  const changes=proposal(p.row,p.event,summary.trim());
  // One atomic local snapshot; the AI has no access to destinations.
  const next=JSON.parse(JSON.stringify(state));
  next.receipts[key]={status:'approved',at:new Date().toISOString(),changes};
  for(const change of changes){
    next.systems[change.target]??={};
    next.systems[change.target][key]=change.value;
  }
  delete next.pending[key];
  return next;
}
const reviewKey='compass-review-v2';
export function reviewState(){
  return JSON.parse(localStorage.getItem(reviewKey)||'null')||
    {events:JSON.parse(localStorage.getItem('donor-compass-demo-v1')||'[]'),pending:{},receipts:{},systems:{}};
}
export function reviewPanel(host,row,date,refresh,decide,append){
  const state=reviewState(),id=row.constituent_id,x=decide(row,state.events,date);
  const node=(tag,text='')=>{const el=document.createElement(tag);el.textContent=text;host.append(el);return el};
  const save=s=>{localStorage.setItem(reviewKey,JSON.stringify(s));refresh()};
  const button=(text,fn)=>{const b=node('button',text);b.type='button';b.onclick=async()=>{try{await fn()}catch(e){alert(e.message)}};return b};
  const check=text=>{const l=node('label');const c=document.createElement('input');c.type='checkbox';l.append(c,' '+text);return c};
  node('h4','After outreach · simulation');
  node('p',x.channel_reason);
  node('small','No contact stops all channels. No solicitation stops asks and enrollment. Hold other outreach for staff review.');
  const last=state.events.filter(e=>e.constituent_id===id).at(-1);
  if(last)node('small',last.date+' · '+(last.outcome||last.kind)+(last.intro_used?' · Scott intro used':''));
  const key=Object.keys(state.pending).find(k=>state.pending[k].row.constituent_id===id);
  if(!x.restriction){
    for(const [kind,title] of [['stop','Do not contact'],['no_solicit','Do not solicit']]){
    button(title,()=>{
      if(!confirm('Record “'+title+'” for '+id+' in this demo?'))return;
      const next=reviewState();
      next.events=append(row,next.events,{kind,date});save(next);
    });
  }
  }
  if(key){
    const p=state.pending[key];
    node('h4','Review proposed changes');
    if(p.event.welcome)node('p','Only start the follow-up steps. Never send the initial welcome twice.');
    node('small','Activity recorded locally. No destination updated yet.');
    const origin=node('p',p.origin);
    const summary=node('textarea');summary.value=p.summary;summary.rows=3;summary.setAttribute('aria-label','Proposed action note');
    const preview=node('pre');preview.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.45 system-ui';
    const show=()=>{preview.textContent=proposal(p.row,p.event,summary.value).map(c=>c.target+'\n'+Object.entries(c.value).map(([k,v])=>k+' = '+v).join(' · ')).join('\n\n')};
    summary.oninput=show;show();
    if(location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)){
      const ai=button('Draft with Claude',async()=>{
        ai.disabled=true;approveButton.disabled=true;
        try{
          const resp=await fetch('/proposal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({outcome:p.event.outcome,template:p.event.template})});
          if(!resp.ok)throw Error();
          summary.value=(await resp.json()).summary;origin.textContent='Claude draft · check the facts before approval';show();
        }catch{origin.textContent='Claude unavailable. Review the local draft.'}finally{ai.disabled=false;approveButton.disabled=false}
      });
    }
    const approveButton=button('Approve simulated updates',()=>save(approve(reviewState(),key,summary.value)));
    button('Reject changes',()=>{
      const latest=reviewState();
      if(!latest.pending[key])throw Error('Already processed');
      delete latest.pending[key];latest.receipts[key]={status:'rejected',at:new Date().toISOString()};save(latest);
    });
    return;
  }
  if(last?.key && state.receipts[last.key]){
    const receipt=state.receipts[last.key];
    node('h4',receipt.status==='rejected'?'Rejected · no updates':'Approved · simulated updates saved');
    for(const c of receipt.changes||[])node('p',c.target+' · '+(c.value.summary||c.value.template||c.value.sequence));
  }
  if(x.restriction)return;
  if(x.suggested_channel){
    const welcome=x.email_template==='welcome_email';
    if(welcome)node('p','Welcome email → program impact → optional tour invitation. Confirm opt-in and no previous enrollment. No fundraising ask.');
    if(x.suggested_channel==='email'&&!welcome)node('p',x.email_template==='scott_intro'?'Verified first email. Scott may introduce himself.':'Skip Scott’s introduction.');
    const ok=check(welcome?'Verified permission, first gift and no prior welcome':'Verified contact permission, history and owner');
    const intro=x.email_template==='scott_intro'?check('Included Scott’s introduction'):null;
    const outcomes={phone:['Spoke by phone','Left voicemail','No answer'],email:['Sent email'],handwritten_note:['Mailed handwritten note']};
    const outcome=node('select');outcome.setAttribute('aria-label','Completed action');
    outcomes[x.suggested_channel].forEach(t=>outcome.add(new Option(t,t)));
    if(welcome){
      node('p','Welcome draft · Thank you for supporting our neighbors. We’d love to show you how food reaches local pantries and how you can get involved.');
    }
    const log=button('Record outcome & propose edits',()=>{
      if(!ok.checked)return;
      const next=reviewState();
      if(Object.values(next.pending).some(p=>p.row.constituent_id===id))throw Error('Review the open proposal first.');
      next.events=append(row,next.events,{kind:'sent',date,channel:x.suggested_channel,intro_used:!!intro?.checked,permission:ok.checked});
      const event=next.events.at(-1);
      const key=[id,date,event.channel].join('/');
      Object.assign(event,{key,outcome:outcome.value,template:x.email_template==='scott_intro'&&!intro?.checked?'no_intro':x.email_template||'none'});
      next.pending[key]={row:{constituent_id:id,assigned_role:row.assigned_role},event,
        origin:'Local draft · editable',summary:outcome.value+(welcome?' · new donor welcome':'')+'.'};
      save(next);
    });
    log.disabled=true;ok.onchange=()=>log.disabled=!ok.checked;
  }

}
