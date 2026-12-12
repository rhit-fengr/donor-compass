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
  const welcome=row.first_observed_gift===true && row.reason_code!=='card_failed';
  const enrolled=row.welcome_enrolled || events.some(e=>e.welcome);
  const restricted=row.do_not_contact || events.some(e=>e.kind==='stop') ? 'no_contact' :
    row.do_not_solicit || events.some(e=>e.kind==='no_solicit') ? 'no_solicitation' : null;
  const result=(channel,reason)=>({
    restriction:restricted,
    welcome_status:!welcome?'not_applicable':enrolled?'already_recorded':
      channel==='email'?'verify_permission':'hold',
    suggested_channel:channel, channel_reason:reason,
    review_status:channel?'pending_staff_review':'hold',
    last_contact:last??null, prior_email:emailed?true:row.prior_email??null,
    intro_sent:introduced?true:row.intro_sent??null, intro_status:intro,
    email_template:channel==='email' ?
      welcome?'welcome_email':(row.assigned_role==='Scott' && intro==='eligible'?'scott_intro':'no_intro') : null
  });
  if(restricted==='no_contact') return result(null,'Do not contact · stop all channels and sequences.');
  if(restricted==='no_solicitation') return result(null,'Do not solicit · no asks or enrollment. Review stewardship separately.');
  if(welcome && enrolled)return result(null,'Welcome already recorded. Check the approval receipt before any further action.');
  if(last && Date.parse(today)-Date.parse(last)<14*86400000)
    return result(null,'Contact in the last 14 days. Check the outcome first.');
  const blocked=new Set([...(row.blocked_channels||[]),...events.filter(e=>e.kind==='block').map(e=>e.channel)]);
  const ok=c=>row[channels[c]]===true && !blocked.has(c);
  if(row.reason_code==='card_failed'){
    if(row.preferred_channel && row.preferred_channel!=='email')return result(null,'Reconcile the payment workflow with the preferred channel.');
    return ok('email') ? result('email','Lisa checks the payment status. Use the secure update process only.') : result(null,'No usable email. Check the mailing route with Lisa.');
  }
  if(welcome){
    if(row.sequence_consent===false || !ok('email') || (row.preferred_channel && row.preferred_channel!=='email'))
      return result(null,'Welcome held. Check email preferences and permission. No automatic substitution.');
    return result('email','First observed gift · verify history and opt-in before the welcome series.'+
      (row.amount>=10000?' Also flag a personal thank-you call for Scott.':''));
  }
  if(row.preferred_channel){
    if(!ok(row.preferred_channel)) return result(null,'Preferred channel unavailable or blocked. Ask staff.');
    return result(row.preferred_channel,'Donor stated this preference.');
  }
  if(row.reason_code==='thank' && row.amount>=10000 && ok('phone'))
    return result('phone','Personal major-gift thank-you.');
  if(row.reason_code==='thank' && row.amount>=250 && ok('phone'))
    return result('phone','Personal thanks within 48 hours. Check whether already acknowledged.');
  if(row.reason_code==='docket'){
    const target=row.channel==='Card' ? (ok('email')?'email':'phone') : {Phone:'phone',Email:'email'}[row.channel];
    return ok(target)?result(target,'Team docket recommendation. Check permissions.'):result(null,'Verify the original docket channel first.');
  }
  if(row.reason_code==='renew' && row.assigned_role==='Scott' && ok('phone'))
    return result('phone','Personal renewal conversation for a major gift.');
  if(ok('email')) return result('email','Email is available for a short follow-up.');
  if(ok('phone')) return result('phone','Email unavailable. Confirm the number before calling.');
  // Reserve handwritten notes for an explicit preference with a verified address.
  return result(null,'No suitable route confirmed.');
}

// Record only completed actions, never drafts, previews or approvals.
export function record(row,ledger,{date,kind,channel,intro_used=false,permission=false}) {
  if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||
     new Date(date).toISOString().slice(0,10)!==date) throw Error('Invalid date');
  if(!['sent','block','stop','no_solicit'].includes(kind) || (kind==='block' && !Object.hasOwn(channels,channel)))
    throw Error('Unknown action');
  if(ledger.some(e=>e.constituent_id===row.constituent_id && e.date>date))throw Error('Check later activity before backdating');
  const decision=route(row,ledger,date);
  if(kind==='sent' && channel!==decision.suggested_channel)throw Error('Recheck the suggested channel');
  const welcome=kind==='sent' && decision.email_template==='welcome_email';
  if(welcome && permission!==true)throw Error('Confirm welcome opt-in and no prior enrollment');
  if(intro_used && !(kind==='sent' && channel==='email' && decision.email_template==='scott_intro'))
    throw Error('Introduction unavailable');
  return [...ledger,{constituent_id:row.constituent_id,date,kind,channel:channel??null,intro_used,welcome}];
}
