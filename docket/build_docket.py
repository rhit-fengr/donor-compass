#!/usr/bin/env python3
"""
Docket: a second brain for MCFB's development team, built on Raiser's Edge exports.

Three tabs in docket/docket.html:
  Today      the top 10 contacts for one person (Scott: phone calls), each with a
             full donor profile, contact history and call context
  Dashboard  follow-ups, giving, calls and team activity
  Weekly     who gave this week, how much, and the thank-yous still to send

Ownership by tier (from the team): large donors Scott, mid-tier Courtney,
smaller donors Lisa. Failed monthly cards always go to Lisa, by email.

Reads data/p2_constituents.csv, p2_gifts.csv, p2_contact_log.csv, p2_appeals.csv,
docket/zip_area_tier.csv and (if present) docket/sample_mailchimp_INVENTED.csv.
Donor IDs only. Nothing is sent and nothing is written back to Raiser's Edge.

  python3 docket/build_docket.py --date 2026-12-12
"""
import argparse, csv, datetime as dt, json, math, os, statistics
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# ---------------- the rules: edit these ----------------
RULES = {
    "large_tier": 2500,      # best year or largest gift at/above this -> Scott
    "mid_tier": 500,         # at/above this -> Courtney; below -> Lisa
    "agenda_size": 10,       # Today tab: the first 10 of each person's outreach list
    "outreach_size": {"Scott": 30, "Courtney": 24, "Lisa": 30},   # Outreach tab: the week's list
    "new_donor_days": 90,
    "recent_touch_days": 30,
    "once_a_year_window": (-21, 30),
    "upgrade_max_best_year": 2500,
    "thank_call": 10000,     # $10k+ gift -> personal call (Scott)
    "thank_quick": 250,      # $250+ -> daily alert, personal note or call
    "thank_card": 100,       # $100+ -> handwritten card
}
PEOPLE = {
    "Scott": "Donor stewardship · large donors ($2,500+)",
    "Courtney": "Director of Development · mid-tier donors ($500–$2,499)",
    "Lisa": "Development Manager · smaller donors, failed cards",
}
# Who's who in the contact log. Staff roles in the export -> person. Edit to match reality.
ROLE_TO_PERSON = {"Donor Relations": "Scott", "Development Director": "Courtney", "Development Coordinator": "Lisa"}
PROOF = {"meals_per_dollar": 5, "program_pct": 96, "partner_agencies": 95, "sq_ft": "80,000"}
TIER_SCORE = {"High": 300, "Medium": 200, "Low": 100}


def d(s):
    return dt.date.fromisoformat(s) if s else None


def money(x):
    return f"${x:,.0f}"


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def nice(x):
    for step in (25, 50, 100, 250, 500, 1000, 2500, 5000):
        if x <= step * 10:
            return max(step, int(round(x / step)) * step)
    return int(round(x / 5000)) * 5000


def ago(days):
    if days is None:
        return ""
    if days < 1:
        return "today"
    if days < 60:
        return f"{days} day{'s' if days != 1 else ''} ago"
    return f"{round(days / 30.4)} months ago"


def fy_of(day):
    return day.year + (1 if day.month >= 7 else 0)


def build(today):
    cons = load(os.path.join(DATA, "p2_constituents.csv"))
    gifts = [g for g in load(os.path.join(DATA, "p2_gifts.csv")) if d(g["gift_date"]) <= today]
    log = [r for r in load(os.path.join(DATA, "p2_contact_log.csv")) if d(r["date"]) <= today]
    appeals = {r["appeal_code"]: r["appeal_name"] for r in load(os.path.join(DATA, "p2_appeals.csv"))}
    zips = {r["zip"]: r for r in load(os.path.join(HERE, "zip_area_tier.csv"))}
    email = defaultdict(list)
    mc = os.path.join(HERE, "sample_mailchimp_INVENTED.csv")
    if os.path.exists(mc):
        for r in load(mc):
            email[r["constituent_id"]].append(r)
    con = {c["constituent_id"]: c for c in cons}
    demo = {}
    dp = os.path.join(HERE, "sample_demographics_INVENTED.csv")
    if os.path.exists(dp):
        demo = {r["constituent_id"]: r for r in load(dp)}

    by_donor = defaultdict(list)
    for g in gifts:
        g["_date"], g["_amt"] = d(g["gift_date"]), float(g["amount"] or 0)
        if g["acknowledged"] == "yes" and g["acknowledged_on"] and d(g["acknowledged_on"]) > today:
            g["acknowledged"], g["acknowledged_on"] = "no", ""
        by_donor[g["constituent_id"]].append(g)
    through = max(g["_date"] for g in gifts)
    touches = defaultdict(list)
    for r in log:
        r["_date"] = d(r["date"])
        r["person"] = ROLE_TO_PERSON.get(r["staff_role"], r["staff_role"])
        touches[r["constituent_id"]].append(r)

    months = []
    y, m = today.year, today.month
    for _ in range(24):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    months.reverse()

    rows = []
    for c in cons:
        cid = c["constituent_id"]
        gs = sorted(by_donor[cid], key=lambda g: g["_date"])
        mg = [g for g in gs if g["_amt"] > 0]
        tl = sorted(touches[cid], key=lambda r: r["_date"])
        vol = float(c["volunteer_hours_last_12_mo"] or 0)
        if not mg and c["monthly_status"] != "Card failed" and vol == 0:
            continue
        dns = c["do_not_solicit"] == "yes"
        convo = [t for t in tl if t["contact_type"] != "Thank-you card"]
        recent_convo = convo and (today - convo[-1]["_date"]).days <= RULES["recent_touch_days"]

        first = d(c["first_gift_date"])
        lifetime = float(c["lifetime_giving_since_2024"] or 0)
        largest = float(c["largest_gift"] or 0)
        avg = statistics.mean(g["_amt"] for g in mg) if mg else 0
        fy_tot = defaultdict(float)
        for g in mg:
            fy_tot[fy_of(g["_date"])] += g["_amt"]
        best_year = max(fy_tot.values()) if fy_tot else 0
        capacity = max(largest, best_year)
        tenure = (today.year - first.year) * 12 + today.month - first.month if first else 0
        gave_fy27 = c["gave_fy27_so_far"] == "yes"
        lapsing = c["gave_fy26"] == "yes" and not gave_fy27
        daf = any("DAF" in g["payment_method"] for g in gs)
        stock = any(g["payment_method"] == "Stock" for g in gs)
        events = [e for e in c["events_attended"].split(";") if e]
        area = zips.get(c["zip"], {})
        area_tier = area.get("area_tier", "Unknown")

        rec = sorted({(g["_date"].year, g["_date"].month) for g in gs if g["gift_type"] == "Recurring"})
        streak = 0
        if rec:
            yy, mm = rec[-1]
            s = set(rec)
            while (yy, mm) in s:
                streak += 1
                yy, mm = (yy, mm - 1) if mm > 1 else (yy - 1, 12)
        streak = streak if rec else (tenure if c["gave_fy25"] == "yes" and c["gave_fy26"] == "yes" else 0)

        usual, dtu = None, None
        one = [g for g in mg if g["gift_type"] in ("One-time", "Grant")]
        yrs = {g["_date"].year for g in one}
        if len(yrs) >= 2 and len(one) <= len(yrs) + 1:
            doys = [g["_date"].timetuple().tm_yday for g in one]
            if max(doys) - min(doys) <= 45:
                usual = dt.date(today.year, 1, 1) + dt.timedelta(days=int(statistics.median(doys)) - 1)
                dtu = (usual - today).days

        em = email.get(cid, [])
        opens = [e for e in em if e["opened"] == "yes"]
        unthanked = [g for g in mg if g["acknowledged"] != "yes"]
        unthanked_amt = sum(g["_amt"] for g in unthanked)
        tours = [t for t in tl if t["contact_type"] == "Warehouse tour"]
        tour_ask = [t for t in tl if t["outcome"] == "Asked for a tour" and t["contact_type"] != "Warehouse tour"
                    and (today - t["_date"]).days <= 120 and not any(x["_date"] >= t["_date"] for x in tours)]
        pledge = [t for t in tl if t["outcome"] == "Will give at year end" and fy_of(t["_date"]) == fy_of(today)
                  and not any(g["_date"] > t["_date"] for g in mg)]

        parts = []
        def add(label, pts):
            if pts:
                parts.append([label, round(pts)])
        add(f"Best year or gift {money(capacity)}", min(40, 8 * math.log10(1 + capacity)))
        add("Gives through a donor-advised fund", 10 if daf else 0)
        add("Has given stock", 10 if stock else 0)
        add(f"Giving society {c['giving_society_fy26']}", 5 if c["giving_society_fy26"] else 0)
        add(f"{len(events)} gala/event{'s' if len(events) != 1 else ''}", min(9, 3 * len(events)))
        add("Gave two years running", 6 if c["gave_fy25"] == "yes" and c["gave_fy26"] == "yes" else 0)
        add(f"{vol:g} volunteer hours", min(8, vol / 5))
        add(f"Toured the warehouse", 6 if tours else 0)
        cap_score = min(100, sum(p[1] for p in parts))

        flags, reasons, tier = [], [], None
        def hit(flag, t, reason):
            nonlocal tier
            flags.append(flag); reasons.append(reason)
            if tier is None or TIER_SCORE[t] > TIER_SCORE[tier]:
                tier = t

        recent_gift = mg and (today - mg[-1]["_date"]).days <= 21
        if c["monthly_status"] == "Card failed":
            how = "Email" if c["has_email"] == "yes" else "Verify a permitted email route"
            hit("Card failed", "High", f"Monthly {money(float(c['monthly_amount'] or 0))} card failed. {how} to update the card before the gift lapses.")
        if unthanked:
            hit("Not thanked", "High" if unthanked_amt >= RULES["thank_quick"] else "Medium",
                f"{money(unthanked_amt)} given {unthanked[-1]['_date']:%b %d} hasn't been thanked yet.")
        if pledge:
            hit("Year-end pledge", "High", f"Said they'd give at year end ({pledge[-1]['_date']:%b %d}, {pledge[-1]['contact_type'].lower()}). Nothing in yet.")
        if tour_ask:
            hit("Asked for a tour", "High", f"Asked for a tour on {tour_ask[-1]['_date']:%b %d} and hasn't had one. Book it.")
        if first and (today - first).days <= RULES["new_donor_days"] and mg:
            hit("1st time", "High", f"First gift of {money(mg[0]['_amt'])} on {first:%b %d}. Welcome them in the first 90 days.")
        if capacity >= 5000 and (lapsing or recent_gift):
            hit("Large donor", "High", f"{money(capacity)} best year, nothing yet this fiscal year." if lapsing
                else f"Just gave {money(mg[-1]['_amt'])}. A personal thank-you call.")
        if daf and lapsing:
            hit("DAF", "High" if capacity >= 1000 else "Medium", "Gives through a donor-advised fund and hasn't recommended a grant this year. DAF grants cluster in December.")
        if ((daf or stock or c["giving_society_fy26"]) and (events or vol >= 10)
                and 0 < best_year < RULES["upgrade_max_best_year"] and mg and (today - mg[-1]["_date"]).days <= 730):
            hit("Could give more", "High", f"Gives about {money(best_year)} a year, but the record points higher. Invite for coffee and a tour.")
        if usual and not gave_fy27 and RULES["once_a_year_window"][0] <= dtu <= RULES["once_a_year_window"][1]:
            n = abs(dtu)
            hit("Once a year", "Medium", f"Usually gives around {usual:%b %d}, {n} day{'s' if n != 1 else ''} {'from now' if dtu >= 0 else 'late this year'}.")
        if lapsing and streak >= 12 and "Once a year" not in flags:
            hit("Consistent", "Medium", f"Gave steadily for {streak} months, nothing yet this fiscal year.")
        if c["monthly_status"] == "Ended by donor" and mg and (today - mg[-1]["_date"]).days <= 120:
            hit("Monthly ended", "Medium", "Ended their monthly gift recently. A check-in, not an ask.")
        if vol >= 10 and not gave_fy27:
            hit("Volunteer", "Medium", f"Volunteered {vol:g} hours but hasn't given this year. Invite them on a tour.")
        if lapsing and not flags:
            hit("Lapsing", "Low", f"Gave {money(fy_tot.get(fy_of(today) - 1, 0))} last fiscal year, not yet this one.")
        if not flags:
            continue

        # who owns it: tiers from the team; failed cards always Lisa
        if "Card failed" in flags:
            owner = "Lisa"
        elif capacity >= RULES["large_tier"] or "Could give more" in flags:
            owner = "Scott"
        elif capacity >= RULES["mid_tier"]:
            owner = "Courtney"
        else:
            owner = "Lisa"

        dm = demo.get(cid, {})
        age_band, gender = dm.get("age_band", ""), dm.get("gender", "")
        welcome = "1st time" in flags and "Card failed" not in flags
        if "Card failed" in flags or welcome:
            channel = "Email" if c["has_email"] == "yes" else "Hold"
        elif c["has_phone"] == "yes" and (owner == "Scott" or capacity >= 1000 or flags[0] in ("Year-end pledge", "Asked for a tour")):
            channel = "Phone"
        elif c["has_email"] == "yes":
            channel = "Email"
        else:
            channel = "Phone" if c["has_phone"] == "yes" else "Hold"

        last_touch = tl[-1] if tl else None
        last3 = [t["contact_type"] for t in tl[-3:]]
        if last_touch and last_touch["contact_type"] == "Phone call" and (today - last_touch["_date"]).days <= 90:
            variety = f"Last touch was a phone call {ago((today - last_touch['_date']).days)}. Keep this one short, or switch to a note."
        elif last3 and all(x == "Thank-you card" for x in last3):
            variety = ("The last touch was a card." if len(last3) == 1 else f"The last {len(last3)} touches were all cards.") + " A call is a welcome change."
        elif not tl:
            variety = "No one on the team has contacted them yet. This is the first personal touch."
        else:
            variety = f"Recent touches: {', '.join(x.lower() for x in last3)}."

        ask, ask_note = None, ""
        if dns or welcome or channel == "Hold":
            ask_note = "Review permission first; no fundraising ask."
        elif flags[0] == "Card failed":
            ask, ask_note = float(c["monthly_amount"] or 0), "a month, restart the same gift"
        elif flags[0] in ("Not thanked", "1st time", "Monthly ended", "Volunteer", "Asked for a tour"):
            ask_note = {"Asked for a tour": "No ask yet. Book the tour.", "Volunteer": "No ask. Invite to a tour."}.get(flags[0], "No ask. Thank and listen.")
        elif flags[0] == "Could give more":
            ask, ask_note = nice(max(best_year * 2, 1000)), "about twice their best year, after a tour"
        elif best_year:
            ask, ask_note = nice(best_year * 1.1), "their best year, plus 10%"

        talk = []
        if ask and flags[0] != "Card failed":
            talk.append(f"{money(ask)} provides about {ask * PROOF['meals_per_dollar']:,.0f} meals.")
        elif mg:
            talk.append(f"Their last gift of {money(mg[-1]['_amt'])} provided about {mg[-1]['_amt'] * PROOF['meals_per_dollar']:,.0f} meals.")
        if capacity >= 5000:
            talk.append(f"{PROOF['program_pct']} cents of every dollar goes to programs.")
        talk.append(f"Gifts reach neighbors through {PROOF['partner_agencies']} partner agencies.")
        if not tours:
            talk.append(f"They haven't toured yet. Offer coffee and a walk through the {PROOF['sq_ft']} sq ft warehouse.")
        if vol:
            talk.append(f"Thank them for {vol:g} volunteer hours this year.")
        if any("Backpack" in t["outcome"] for t in tl):
            talk.append("They've asked about the Backpack program before. Bring an update.")

        lt_days = (today - last_touch["_date"]).days if last_touch else None
        brief = (f"{c['constituent_type']} donor for {tenure} months, {money(lifetime)} across {int(c['gift_count'] or 0)} gift{'' if int(c['gift_count'] or 0) == 1 else 's'}"
                 + (f", best year {money(best_year)}" if best_year else "") + ". "
                 + (f"Last contact was a {last_touch['contact_type'].lower()} from {last_touch['person']} {ago(lt_days)}"
                    + (f" ({last_touch['outcome'].lower()})" if last_touch['outcome'] not in ('Sent', '') else "") + ". "
                    if last_touch else "No contact from the team on record. ")
                 + (f"First gift came by {c['first_gift_channel'].replace('DAF', 'DAF').lower().replace('daf', 'DAF')} on {first:%b %d, %Y}. " if first else "")
                 + reasons[0])

        # ---- when it's due ----
        f0 = flags[0]
        ye = dt.date(today.year, 12, 31) if today.month >= 7 else today + dt.timedelta(days=14)
        if f0 == "Card failed":
            last_rec = max((g["_date"] for g in gs if g["gift_type"] == "Recurring"), default=today)
            due, due_why = last_rec + dt.timedelta(days=35), "a month after the last monthly gift went through"
        elif f0 == "Not thanked":
            g0 = unthanked[0]
            quick = g0["_amt"] >= RULES["thank_quick"]
            due, due_why = g0["_date"] + dt.timedelta(days=2 if quick else 7), "thank within 48 hours" if quick else "thank within a week"
        elif f0 == "1st time":
            due, due_why = first + dt.timedelta(days=14), "welcome within two weeks of the first gift"
        elif f0 == "Year-end pledge":
            due, due_why = ye, "pledged for year end"
        elif f0 == "Asked for a tour":
            due, due_why = tour_ask[-1]["_date"] + dt.timedelta(days=14), "book within two weeks of the request"
        elif f0 == "Once a year" and usual:
            due, due_why = usual, "their usual gift date"
        elif f0 in ("Large donor", "DAF") and recent_gift:
            due, due_why = mg[-1]["_date"] + dt.timedelta(days=2), "thank within 48 hours"
        elif f0 in ("Large donor", "DAF"):
            due, due_why = min(ye, dt.date(today.year, 12, 20)) if today.month == 12 else ye, "before year-end giving closes"
        else:
            due, due_why = today + dt.timedelta(days=7), "this week"

        timeline = []
        mt = defaultdict(float)
        for g in mg:
            mt[(g["_date"].year, g["_date"].month)] += g["_amt"]
        for ym in months:
            timeline.append(round(mt.get(ym, 0)))

        score = (TIER_SCORE[tier] + 12 * math.log10(1 + capacity) + 6 * (len(flags) - 1) + cap_score / 4
                 + (8 if channel == "Phone" else 0) + (10 if dtu is not None and abs(dtu) <= 14 else 0))

        rows.append({
            "id": cid, "type": c["constituent_type"], "zip": c["zip"], "area_tier": area_tier,
            "age_band": age_band, "gender": gender, "tours_n": len(tours),
            "area_income": int(area["median_household_income"]) if area else None,
            "owner": owner, "rm": c["assigned_to"] or "Unassigned", "dns": dns, "recent_convo": bool(recent_convo),
            "welcome": welcome, "has_phone": c["has_phone"] == "yes", "has_email": c["has_email"] == "yes",
            "due": due.isoformat(), "due_why": due_why,
            "priority": tier, "channel": channel, "flags": flags, "reasons": reasons, "reason": reasons[0],
            "score": round(score, 1), "cap_score": round(cap_score), "cap_parts": parts,
            "ask": ask, "ask_note": ask_note, "talk": talk, "brief": brief, "variety": variety,
            "avg_gift": round(avg), "lifetime": round(lifetime), "best_year": round(best_year), "capacity": round(capacity),
            "gift_count": int(c["gift_count"] or 0), "tenure": tenure,
            "first_gift": first.isoformat() if first else "", "first_channel": c["first_gift_channel"],
            "last_gift": mg[-1]["gift_date"] if mg else "", "last_amount": round(mg[-1]["_amt"]) if mg else 0,
            "last_touch": ({"date": last_touch["date"], "type": last_touch["contact_type"], "person": last_touch["person"],
                            "ago": ago(lt_days)} if last_touch else None),
            "usual": usual.strftime("%b %d") if usual else "", "dtu": dtu,
            "volunteer_hours": vol, "events": events, "society": c["giving_society_fy26"], "daf": daf,
            "monthly": c["monthly_status"], "monthly_amount": c["monthly_amount"],
            "toured": tours[-1]["date"] if tours else "",
            "timeline": timeline,
            "contacts": [{"date": t["date"], "type": t["contact_type"], "person": t["person"], "role": t["staff_role"],
                          "outcome": t["outcome"]} for t in reversed(tl)],
            "emails": [{"campaign": e["campaign"], "date": e["sent_date"], "opened": e["opened"] == "yes",
                        "clicked": e["clicked"] == "yes"} for e in em],
            "gifts": [{"date": g["gift_date"], "amount": round(g["_amt"]), "method": g["payment_method"],
                       "appeal": appeals.get(g["appeal_code"], g["appeal_code"]), "thanked": g["acknowledged"] == "yes"}
                      for g in reversed(mg[-12:])],
        })

    rows.sort(key=lambda r: -r["score"])
    lo, hi = min((r["score"] for r in rows), default=0), max((r["score"] for r in rows), default=0)
    for r in rows:
        r["score100"] = round(100 * (r["score"] - lo) / (hi - lo)) if hi > lo else 50
    agenda, pool = {}, {}
    for who in PEOPLE:
        mine = [r for r in rows if r["owner"] == who and not r["dns"] and not r["recent_convo"]]
        pool[who] = len(mine)
        if who == "Scott":  # Scott's agenda is phone calls
            calls = [r for r in mine if r["channel"] == "Phone"]
            mine = calls + [r for r in mine if r["channel"] != "Phone"]
        agenda[who] = mine[:RULES["outreach_size"][who]]

    # ---------------- dashboard ----------------
    fy = fy_of(today)
    fy_start = dt.date(fy - 1, 7, 1)
    ly_today = through.replace(year=through.year - 1)  # compare like for like: data runs through `through`
    ly_start = dt.date(fy - 2, 7, 1)
    this_fy = [g for g in gifts if fy_start <= g["_date"] <= through and g["_amt"] > 0]
    last_fy = [g for g in gifts if ly_start <= g["_date"] <= ly_today and g["_amt"] > 0]
    def mon_series(gl, start):
        out = []
        for i in range(12):
            mm = (start.month - 1 + i) % 12 + 1
            yy = start.year + (start.month - 1 + i) // 12
            if dt.date(yy, mm, 1) > (through if start == fy_start else ly_today):
                break
            out.append(round(sum(g["_amt"] for g in gl if g["_date"].year == yy and g["_date"].month == mm)))
        return out
    gave26 = [c for c in cons if c["gave_fy26"] == "yes"]
    retained = sum(c["gave_fy27_so_far"] == "yes" for c in gave26)

    month_keys = []
    y, m = today.year, today.month
    for _ in range(6):
        month_keys.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    month_keys.reverse()
    touches_by = {p: [sum(1 for r in log if r["person"] == p and (r["_date"].year, r["_date"].month) == ym) for ym in month_keys]
                  for p in PEOPLE}
    this_month = [r for r in log if (r["_date"].year, r["_date"].month) == (today.year, today.month)]
    type_this_fy = Counter(r["contact_type"] for r in log if r["_date"] >= fy_start)
    feed = [{"date": r["date"], "person": r["person"], "type": r["contact_type"], "id": r["constituent_id"],
             "outcome": r["outcome"]} for r in sorted(log, key=lambda r: r["_date"], reverse=True)[:18]]

    def converted(kind):
        hits = tot = 0
        for r in log:
            if r["contact_type"] != kind or (today - r["_date"]).days < 30:
                continue
            tot += 1
            if any(r["_date"] < g["_date"] <= r["_date"] + dt.timedelta(days=180) and g["_amt"] > 0
                   for g in by_donor[r["constituent_id"]]):
                hits += 1
        return hits, tot
    unthanked_all = [g for g in gifts if g["_amt"] > 0 and g["acknowledged"] != "yes"]
    open_tours = [r for r in rows if "Asked for a tour" in r["flags"]]
    pledges = [r for r in rows if "Year-end pledge" in r["flags"]]
    dash = {
        "fy_label": f"FY{str(fy)[-2:]}", "fy_total": round(sum(g["_amt"] for g in this_fy)),
        "ly_total": round(sum(g["_amt"] for g in last_fy)),
        "fy_gifts": len(this_fy), "ly_gifts": len(last_fy),
        "fy_donors": len({g["constituent_id"] for g in this_fy}), "ly_donors": len({g["constituent_id"] for g in last_fy}),
        "new_donors": sum(1 for c in cons if c["first_gift_date"] and d(c["first_gift_date"]) >= fy_start),
        "retention": round(100 * retained / len(gave26)) if gave26 else 0, "retained": retained, "gave_last": len(gave26),
        "month_labels": [dt.date(2000, (fy_start.month - 1 + i) % 12 + 1, 1).strftime("%b") for i in range(12)],
        "fy_months": mon_series(this_fy, fy_start), "ly_months": mon_series(last_fy, ly_start),
        "touch_months": [dt.date(yy, mm, 1).strftime("%b") for yy, mm in month_keys], "touches_by": touches_by,
        "this_month": {p: dict(Counter(r["contact_type"] for r in this_month if r["person"] == p)) for p in PEOPLE},
        "type_this_fy": dict(type_this_fy),
        "feed": feed,
        "followups": [
            {"label": "Gifts not yet thanked", "n": len(unthanked_all), "sub": money(sum(g['_amt'] for g in unthanked_all)), "go": "weekly"},
            {"label": "Failed monthly cards", "n": sum(1 for c in cons if c["monthly_status"] == "Card failed"), "sub": "Lisa, by email", "go": "Lisa"},
            {"label": "Tour requests not booked", "n": len(open_tours), "sub": ", ".join(r["id"] for r in open_tours[:3]), "go": None},
            {"label": "Year-end pledges still open", "n": len(pledges), "sub": ", ".join(r["id"] for r in pledges[:3]), "go": None},
            {"label": "First-time donors, last 90 days", "n": sum(1 for r in rows if "1st time" in r["flags"]), "sub": "welcome window", "go": None},
            {"label": "Large donors quiet this year", "n": sum(1 for r in rows if r["flags"][0] == "Large donor" or ("Large donor" in r["flags"] and "nothing yet" in r["reason"])), "sub": "Scott", "go": "Scott"},
        ],
        "conversion": {k: converted(k) for k in ("Warehouse tour", "Phone call", "Meeting")},
        "portfolio": {p: sum(1 for r in rows if r["owner"] == p) for p in PEOPLE},
        "dns": sum(1 for c in cons if c["do_not_solicit"] == "yes"),
    }

    # ---------------- weekly report ----------------
    weeks = []
    monday = today - dt.timedelta(days=today.weekday())
    for i in range(6):
        ws = monday - dt.timedelta(days=7 * i)
        we = ws + dt.timedelta(days=6)
        wk = sorted([g for g in gifts if ws <= g["_date"] <= we and g["_amt"] > 0], key=lambda g: -g["_amt"])
        items = []
        for g in wk:
            c = con.get(g["constituent_id"], {})
            first_gift = c.get("first_gift_date") == g["gift_date"]
            new_monthly = g["gift_type"] == "Recurring" and not any(
                x["gift_type"] == "Recurring" and x["_date"] < g["_date"] for x in by_donor[g["constituent_id"]])
            amt = g["_amt"]
            if c.get("do_not_solicit") == "yes":
                how, who = "Do not solicit · hold for staff review", "Lisa"
            elif first_gift:
                how = "Welcome email · confirm opt-in and prior enrollment" if c.get("has_email")=="yes" else "Hold · missing email"
                if amt >= RULES["thank_call"]:
                    how += " · Scott call review"
                who = "Scott" if amt >= RULES["thank_call"] else "Lisa"
            elif amt >= RULES["thank_call"]:
                how, who = "Personal call", "Scott"
            elif amt >= RULES["thank_quick"]:
                how = "Call within 48 hours" if c.get("has_phone")=="yes" else "Email within 48 hours"
                who = "Scott" if amt >= RULES["large_tier"] else "Courtney" if amt >= RULES["mid_tier"] else "Lisa"
            else:
                how, who = "Email thank-you", "Lisa"
            if how.startswith("Email") and c.get("has_email")!="yes":
                how = "Call" if c.get("has_phone")=="yes" else "Hold · no verified channel"
            if how == "Personal call" and c.get("has_phone")!="yes":
                how = "Review missing phone"
            items.append({"id": g["constituent_id"], "date": g["gift_date"], "amount": round(amt), "method": g["payment_method"],
                          "appeal": appeals.get(g["appeal_code"], g["appeal_code"]), "type": c.get("constituent_type", ""),
                          "first": first_gift, "new_monthly": new_monthly, "thanked": g["acknowledged"] == "yes",
                          "thanked_on": g["acknowledged_on"], "how": how, "who": who})
        cut = min(we, through)
        prev = [g for g in gifts if ws - dt.timedelta(days=7) <= g["_date"] <= cut - dt.timedelta(days=7) and g["_amt"] > 0]
        weeks.append({"start": ws.isoformat(), "end": we.isoformat(), "label": f"{ws:%b %d} – {we:%b %d}",
                      "total": round(sum(x["amount"] for x in items)), "count": len(items),
                      "donors": len({x["id"] for x in items}), "partial": we > through, "through": through.isoformat(), "prev_total": round(sum(g["_amt"] for g in prev)),
                      "by_appeal": Counter({}) and {} or dict(Counter({x["appeal"]: 0 for x in items})),
                      "items": items})
        agg = defaultdict(float)
        for x in items:
            agg[x["appeal"]] += x["amount"]
        weeks[-1]["by_appeal"] = sorted([[k, round(v)] for k, v in agg.items()], key=lambda kv: -kv[1])
    data_through = max(g["gift_date"] for g in gifts)
    return agenda, pool, dash, weeks, data_through, rows


def logo_uri():
    import base64
    p = os.path.join(HERE, "mcfb_logo_white.png")
    return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode() if os.path.exists(p) else ""


def dc_logo_uri():
    import base64
    p = os.path.join(HERE, "donor_compass_logo.png")
    if not os.path.exists(p):
        return ""
    return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()


def payload(today):
    """Everything the page needs from the exports, as one dict. Also called from the browser (Pyodide) after an upload."""
    agenda, pool, dash, weeks, through, profiles = build(today)
    meta = {"date": today.isoformat(), "date_long": f"{today:%A, %B} {today.day}", "people": PEOPLE, "pool": pool,
            "proof": PROOF, "data_through": through, "role_map": ROLE_TO_PERSON,
            "has_email_sample": os.path.exists(os.path.join(HERE, "sample_mailchimp_INVENTED.csv")),
            "has_demo_sample": os.path.exists(os.path.join(HERE, "sample_demographics_INVENTED.csv")),
            "logo": ""}
    return {"meta": meta, "outreach": agenda, "dash": dash, "weeks": weeks}, pool, profiles


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()
    today = d(a.date)
    data, pool, profiles = payload(today)
    agenda = data["outreach"]
    meta = data["meta"]
    meta["logo"] = logo_uri()
    meta["dc_logo"] = dc_logo_uri()
    with open(os.path.join(HERE, f"docket_{today.isoformat()}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["owner", "rank", "constituent_id", "priority", "channel", "reason", "last_contact",
                    "suggested_ask", "capacity_score", "do_not_solicit"])
        for who, rows in agenda.items():
            for i, r in enumerate(rows, 1):
                if i > RULES["agenda_size"]:
                    break
                lt = r["last_touch"]
                w.writerow([who, i, r["id"], r["priority"], r["channel"], r["reason"],
                            f"{lt['type']} {lt['date']}" if lt else "", r["ask"] or "", r["cap_score"], "yes" if r["dns"] else "no"])
    outreach_dir = os.path.join(HERE, "..", "outreach")
    with open(os.path.join(outreach_dir, "v1", "queue.json"), encoding="utf-8") as f:
        queue_data = json.load(f)
    by_id = {r["id"]: r for r in profiles}
    weekly_plan = {name: [] for name in PEOPLE}
    for q in queue_data["queue"]:
        uid, owner = q["constituent_id"], q["assigned_role"]
        if uid not in by_id:
            if today == dt.date(2026, 12, 12):
                raise ValueError(f"Weekly recommendation {uid} has no donor profile")
            continue
        row = dict(by_id[uid])
        code = q["reason_code"]
        flag = {"card_failed": "Card failed", "thank": "Not thanked", "renew": "Lapsing"}.get(code, row["flags"][0])
        if code == "thank":
            due = d(q["gift_date"]) + dt.timedelta(days=2 if q["amount"] >= RULES["thank_quick"] else 7)
            due_why = "thank within 48 hours" if q["amount"] >= RULES["thank_quick"] else "thank within a week"
        elif code == "renew":
            due, due_why = dt.date(2026, 12, 20), "before year-end giving closes"
        else:
            due, due_why = d(row["due"]), row["due_why"]
        row.update(owner=owner, channel={"phone": "Phone", "email": "Email", "handwritten_note": "Card"}.get(q["suggested_channel"], "Hold"),
                   flags=[flag] + [f for f in row["flags"] if f != flag], reason=q["one_line_reason"],
                   reasons=[q["one_line_reason"]] + row["reasons"], due=due.isoformat(), due_why=due_why,
                   weekly_rank=q["rank"], suggested_day=q["suggested_day"], review_row=q)
        if code != "renew":
            row.update(ask=None, ask_note="Stewardship or payment assistance only; no new ask.")
        weekly_plan[owner].append(row)
    with open(os.path.join(HERE, "template.html"), encoding="utf-8") as f:
        page = f.read()
    for module in ("routing", "review"):
        with open(os.path.join(outreach_dir, module + ".mjs"), encoding="utf-8") as f:
            page = page.replace("/*__" + module + "__*/", f.read().replace("export function ", "function "))
    data["weeklyPlan"], data["queueAsOf"] = weekly_plan, queue_data["as_of"]
    # the page carries its own rules, so an upload can be rebuilt in the browser with the same logic
    data["src"] = {"py": open(os.path.abspath(__file__)).read(), "zip": open(os.path.join(HERE, "zip_area_tier.csv")).read()}
    blob = json.dumps(data).replace("</", "<\\/")
    page = page.replace("/*__DATA__*/null", blob)
    with open(os.path.join(HERE, "docket.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    for who in PEOPLE:
        print(f"{who}: outreach {len(agenda[who])} of {pool[who]}; channels {Counter(r['channel'] for r in agenda[who])}; overdue {sum(r['due'] < today.isoformat() for r in agenda[who])}")
    print("week", data["weeks"][0]["label"], data["weeks"][0]["count"], "gifts", data["weeks"][0]["total"])


if __name__ == "__main__":
    main()
