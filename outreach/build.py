"""Build a public, synthetic-only feed. Optional argument: path to the official data folder."""
import csv
import hashlib
import io
import json
import subprocess
import sys

from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AS_OF = date(2026, 12, 12)
SHA = '63eb55d12ff53873a324da889d8c2a4e170dfb4d'
SOURCE = f'https://raw.githubusercontent.com/Houston-Claude-Community/impact-labs-december-2026/{SHA}/data/'
HASHES = {
    'gifts': '94c8cd98a2c4076604502a5ee9b366ba466a87749e4b48603ccf710418e5a94b',
    'constituents': '8232147963a738ea6b7831e143bf66ca6e61ddf4a6a4fc1558a3eed51a0e5069',
    'contact_log': '29ad36389d1435d0e8ec53e42e2484f4e517494f104e4b3c4b11bfbc001d802a',
    'appeals': 'ee5d41d6d1d4232d72a2c609430ee35a28caf31fd9de94222c74d56d21b91a7e',
}

def matches_digest(payload, expected):
    return any(hashlib.sha256(raw).hexdigest() == expected for raw in (payload, payload.replace(b"\r\n", b"\n")))


def read(key):
    name = f'p2_{key}.csv'
    directory = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'data'
    payload = (directory / name).read_bytes()
    if not matches_digest(payload, HASHES[key]):
        raise ValueError(f'{name} differs from the approved sample. No output written.')
    return list(csv.DictReader(io.StringIO(payload.decode('utf-8-sig'))))

def index(rows, field):
    result = {r[field]: r for r in rows}
    if len(result) != len(rows) or '' in result:
        raise ValueError(f'Invalid or duplicate {field}')
    return result

def delta(day):
    return (AS_OF - date.fromisoformat(day)).days

def build():
    src = {k: read(k) for k in HASHES}
    people = index(src['constituents'], 'constituent_id')
    appeals = index(src['appeals'], 'appeal_code')
    gifts, touches = defaultdict(list), defaultdict(list)
    for g in index(src['gifts'], 'gift_id').values():
        if g['constituent_id'] not in people or g['appeal_code'] not in appeals:
            raise ValueError('Unmatched gift')
        if delta(g['gift_date']) >= 0 and Decimal(g['amount']) > 0 and g['gift_type'] != 'Event registration':
            gifts[g['constituent_id']].append(g)
    for t in src['contact_log']:
        if t['constituent_id'] not in people:
            raise ValueError('Unmatched touch')
        if delta(t['date']) >= 0:
            touches[t['constituent_id']].append(t)
    docket = ROOT.parent/'docket'
    def checked(name, digest):
        raw=(docket/name).read_bytes()
        if not matches_digest(raw, digest):
            raise ValueError('Review changed docket fixture before publication')
        return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    agenda=checked('docket_2026-12-12.csv','b54ded2922cb93d8312c94b0ffdcc9eae3e07af812f7de3f0976bb903afa9da3')
    campaigns=checked('sample_mailchimp_INVENTED.csv','8b4fa1637809cc9ac5f6f5dc5e0d57c1bffa1fac2ec0c738f58c8301bd1dc08c')
    by_id=index(agenda,'constituent_id')
    marketing=defaultdict(list)
    for event in campaigns:
        if delta(event['sent_date'])>=0:
            marketing[event['constituent_id']].append(event['sent_date'])
    for a in agenda:
        uid=a['constituent_id']
        d=people[uid]
        first=d['first_gift_date']
        a.update(first_observed_gift=bool(first and 0<=(date(2026,12,12)-date.fromisoformat(first)).days<=90),assigned_role=a['owner'], suggested_day='Docket', one_line_reason=a['reason'],
                 reason_code='card_failed' if d['monthly_status']=='Card failed' else 'docket',
                 do_not_solicit=d['do_not_solicit']!='no',do_not_contact=None,
                 has_phone=d['has_phone']=='yes',has_email=d['has_email']=='yes',has_address=None,
                 last_channel=a['last_contact'],last_contact=max((t['date'] for t in touches[uid]),default=None),
                 last_campaign=max(marketing[uid],default=None),history_complete=False,prior_email=None,intro_sent=None)
    candidates = []
    for uid, d in people.items():
        if d['do_not_solicit'] != 'no' or d['monthly_status'] == 'Ended by donor':
            continue
        events = sorted(touches[uid], key=lambda t:t['date'], reverse=True)
        if events and delta(events[0]['date']) < 14:
            continue
        history = sorted(gifts[uid], key=lambda g:(g['gift_date'], Decimal(g['amount'])), reverse=True)
        if not history:
            continue
        last = history[0]
        pending = [g for g in history if not g['acknowledged_on'] or delta(g['acknowledged_on']) < 0]
        if d['monthly_status'] == 'Card failed':
            if any(t['outcome']=='Updated card' for t in events):
                continue
            priority, code, why = 1, 'card_failed', 'Monthly payment flagged. Confirm it is still unresolved before offering assistance.'
        elif pending:
            last = max(pending, key=lambda g: Decimal(g['amount']))
            if events and events[0]['date'] >= last['gift_date']:
                continue
            priority = 0 if Decimal(last['amount']) >= 10000 else 2
            code, why = 'thank', 'No acknowledgment recorded by the snapshot for this gift.'
        elif d['gave_fy26']=='yes' and d['gave_fy27_so_far']=='no' and not d['monthly_status']:
            priority, code, why = 3, 'renew', 'Gave last fiscal year. No gift recorded since July 1, 2026.'
        else:
            continue
        amount = float(last['amount'])
        org = d['constituent_type'] not in ('Household','Individual')
        fy=defaultdict(Decimal)
        for g in history:
            day=date.fromisoformat(g['gift_date'])
            fy[day.year+(day.month>=7)]+=Decimal(g['amount'])
        tier=max(max(fy.values()),Decimal(d['largest_gift'] or '0'))
        owner = ('Lisa' if code=='card_failed' else by_id[uid]['owner'] if uid in by_id else
                 'Scott' if tier>=2500 else 'Courtney' if tier>=500 else 'Lisa')
        last_by = {k:next((t['date'] for t in events if t['contact_type']==k),None)
                   for k in ('Phone call','Thank-you card','Email','Warehouse tour')}
        gap = abs((date.fromisoformat(last['gift_date']) - date(2025,12,8)).days)
        row = dict(constituent_id=uid, assigned_role=owner, crm_assignment=d['assigned_to'] or None,
                   corporate=org, first_observed_gift=code=='thank' and last==history[-1],last_campaign=max(marketing[uid],default=None), reason_code=code, one_line_reason=why,
                   evidence_date=last['gift_date'] if code!='card_failed' else AS_OF.isoformat(),
                   gift_date=last['gift_date'], amount=amount, appeal=last['appeal_code'],
                   appeal_channel=appeals[last['appeal_code']]['channel'],
                   first_observed=history[-1]['gift_date'], gift_count=len(history),
                   total_since_2024=float(sum(Decimal(g['amount']) for g in history)),
                   latest_gift=history[0]['gift_date'], volunteer_hours=int(d['volunteer_hours_last_12_mo'] or 0),
                   has_phone=d['has_phone']=='yes',has_email=d['has_email']=='yes',has_address=None,
                   do_not_solicit=False,do_not_contact=None,blocked_channels=[],preferred_channel=None,
                   history_complete=False,prior_email=None,intro_sent=None,last_by_channel=last_by,
                   last_contact=events[0]['date'] if events else None,
                   last_channel=events[0]['contact_type'] if events else None,
                   last_result=events[0]['outcome'] if events else None)
        candidates.append(((priority,gap if code=='renew' else 0,-amount,uid),row))
    result = dict(agenda=agenda,schema_version=1,as_of=AS_OF.isoformat(),source_revision=SHA,
                  synthetic=True,source_counts={k:len(v) for k,v in src.items()},
                  candidates=[row for _,row in sorted(candidates)])
    subprocess.run(['node',str(ROOT/'publish.mjs')],input=json.dumps(result),text=True,check=True)

if __name__ == '__main__':
    build()
