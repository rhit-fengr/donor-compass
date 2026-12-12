#!/usr/bin/env python3
"""
Makes an INVENTED Mailchimp-style engagement export, keyed by constituent ID,
so the docket can show "opened 1 of 2 emails" before the real Mailchimp link
exists. Every row is made up. Replace this file with a real export (same
columns: constituent_id, campaign, sent_date, opened, clicked) when ready.
"""
import csv, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(1212)
CAMPAIGNS = [("Holiday email 1", "2026-11-18"), ("Giving Tuesday", "2026-12-01"), ("Holiday email 2", "2026-12-08")]

with open(os.path.join(HERE, "..", "data", "p2_constituents.csv"), newline="") as f:
    cons = [r for r in csv.DictReader(f) if r["has_email"] == "yes"]

with open(os.path.join(HERE, "sample_mailchimp_INVENTED.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["constituent_id", "campaign", "sent_date", "opened", "clicked"])
    for c in cons:
        p = 0.3 + (0.25 if c["gave_fy27_so_far"] == "yes" else 0) + (0.15 if float(c["volunteer_hours_last_12_mo"] or 0) else 0)
        for name, sent in CAMPAIGNS:
            opened = random.random() < p
            clicked = opened and random.random() < 0.3
            w.writerow([c["constituent_id"], name, sent, "yes" if opened else "no", "yes" if clicked else "no"])
print("wrote sample_mailchimp_INVENTED.csv for", len(cons), "donors with email on file")
