// Pure decision function shared by the feed builder and browser. No messaging API.
const channels = {phone:'has_phone',email:'has_email',handwritten_note:'has_address'};
export function route(row, ledger=[], today='2026-12-08') {
  const events=ledger.filter(e=>e.constituent_id===row.constituent_id && e.date<=today);
  const emailed=events.some(e=>e.kind==='sent' && e.channel==='email') ||
    !!row.last_by_channel?.Email || row.prior_email===true || row.intro_sent===true;
  const introduced=row.intro_sent===true || events.some(e=>e.kind==='sent' && e.intro_used);
  const intro=emailed || introduced ? 'suppress' :
    row.history_complete===true && row.prior_email===false && row.intro_sent===false ? 'eligible' : 'unknown';
  const lastSent=events.filter(e=>e.kind==='sent').map(e=>e.date).sort().at(-1);
  const last=[lastSent,row.last_contact].filter(Boolean).sort().at(-1);
  const result=(channel,reason)=>({
    suggested_channel:channel, channel_reason:reason,
    review_status:channel?'pending_staff_review':'hold',
    last_contact:last??null, prior_email:emailed?true:row.prior_email??null,
    intro_sent:introduced?true:row.intro_sent??null, intro_status:intro,
    email_template:channel==='email' ?
      (row.assigned_role==='Scott' && intro==='eligible'?'scott_intro':'no_intro') : null
  });
  if(row.do_not_contact || row.do_not_solicit || events.some(e=>e.kind==='stop'))
    return result(null,'Contact restriction. Stop and reconcile with staff.');
  if(last && Date.parse(today)-Date.parse(last)<14*86400000)
    return result(null,'Contact in the last 14 days. Check the outcome first.');
  const blocked=new Set([...(row.blocked_channels||[]),...events.filter(e=>e.kind==='block').map(e=>e.channel)]);
  const ok=c=>row[channels[c]]===true && !blocked.has(c);
  if(row.reason_code==='card_failed'){
    if(row.preferred_channel && row.preferred_channel!=='email')return result(null,'Reconcile the payment workflow with the preferred channel.');
    return ok('email') ? result('email','Lisa checks the payment status. Use the secure update process only.') : result(null,'No usable email. Check the mailing route with Lisa.');
  }
  if(row.preferred_channel){
    if(!ok(row.preferred_channel)) return result(null,'Preferred channel unavailable or blocked. Ask staff.');
    return result(row.preferred_channel,'Donor stated this preference.');
  }
  if(row.reason_code==='thank' && row.amount>=10000 && ok('phone'))
    return result('phone','Personal major-gift thank-you.');
  if(row.reason_code==='thank' && row.amount>=250 && ok('phone'))
    return result('phone','Personal thanks within 48 hours. Check whether already acknowledged.');
  if(row.reason_code==='thank' && (row.amount>=100 || row.first_observed_gift || row.new_monthly) && ok('handwritten_note'))
    return result('handwritten_note','Personal thanks with a verified mailing route.');
  if(row.reason_code==='docket'){
    const target={Phone:'phone',Email:'email',Card:'handwritten_note'}[row.channel];
    return ok(target)?result(target,'Team docket recommendation. Check permissions.'):result(null,'Verify the original docket channel first.');
  }
  if(row.reason_code==='renew' && row.assigned_role==='Scott' && ok('phone'))
    return result('phone','Personal renewal conversation for a major gift.');
  if(ok('email')) return result('email','Email is available for a short follow-up.');
  if(ok('phone')) return result('phone','Email unavailable. Confirm the number before calling.');
  if(ok('handwritten_note') && row.reason_code!=='card_failed')
    return result('handwritten_note','Verified postal route for personal outreach.');
  return result(null,'No suitable route confirmed.');
}

// Record only completed actions, never drafts, previews or approvals.
export function record(row,ledger,{date,kind,channel,intro_used=false}) {
  if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||
     new Date(date).toISOString().slice(0,10)!==date) throw Error('Invalid date');
  if(!['sent','block','stop'].includes(kind) || (kind!=='stop' && !Object.hasOwn(channels,channel)))
    throw Error('Unknown action');
  if(ledger.some(e=>e.constituent_id===row.constituent_id && e.date>date))throw Error('Check later activity before backdating');
  const decision=route(row,ledger,date);
  if(kind==='sent' && channel!==decision.suggested_channel)throw Error('Recheck the suggested channel');
  if(intro_used && !(kind==='sent' && channel==='email' && decision.email_template==='scott_intro'))
    throw Error('Introduction unavailable');
  return [...ledger,{constituent_id:row.constituent_id,date,kind,channel:channel??null,intro_used}];
}
