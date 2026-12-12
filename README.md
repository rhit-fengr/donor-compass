# Donor Compass — Donors to Call

A privacy-first donor outreach decision-support prototype for the **Montgomery County Food Bank (MCFB)**, built at the Houston Claude Code Impact Lab on December 12, 2026.

## Goal
Help the Development team identify 15–25 appropriate donor follow-ups each week, explain why each action is recommended, and organize work for a coordinator working Tuesday–Thursday.

## Try the approval flow in one minute

Open [Docket](docket/docket.html) in a browser. Choose **Lisa → C105856 → After outreach**. Verify the simulated permissions, record the email and edit the proposed note. Approve once to update the simulated CRM action, staff email history and welcome journey. Reopen the profile to see the receipt.

- Use [30 docket rows](outreach/v1/docket.json), [20 weekly recommendations](outreach/v1/queue.json) or [11 test cases](outreach/v1/scenarios.json). These views overlap. Join by constituent ID.
- [Routing and setup](outreach/README.md) explains channels and first-email checks. [Architecture](outreach/INTEGRATION.md) separates the demo from the future private service.
- Run `python3 outreach/serve.py` for optional Claude drafting on localhost. The offline page and GitHub Pages use editable rule-based drafts.

## Team collaboration
This repository is the shared workspace for our five-person team. The existing Docket is the main interface. See the [integration guide](outreach/INTEGRATION.md) for component boundaries and verification.

- Read [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for suggested scope, requirements, questions, and integration ideas.
- Official challenge: [Problem 2 — Donors to call](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/problems/2-donors-to-call.md)
- [Sample data and dictionary](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/data/README.md)
- [Judging](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/JUDGING.md) · [Submission instructions](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/SUBMITTING.md)

## Non-negotiable boundaries
Synthetic sample data only. Use donor IDs, not names or contact details. Do not write to Raiser's Edge, automatically contact donors, or commit secrets. Staff review every recommendation.

## Working together
Keep main demo-ready; use short-lived feature branches and pull requests. Coordinate file ownership before editing overlapping files. Merge only after a teammate reviews the change.

## Submission
Deadline: **3:30 PM Central, December 12, 2026**. Public repository, README, and an approximately 90-second demo video (maximum two minutes). Update this README with the final team members, actual implementation, setup steps, real vs. simulated features, and next steps before submission.

## Implementation: Docket (`docket/`)
A second brain for the development team that sits beside Raiser's Edge. One HTML page with three tabs:

- **Today:** a timed list of the top 10 contacts for one person (Scott's are phone calls). Each opens a donor profile with giving and contact history, call context, a suggested ask and talking points.
- **Dashboard:** follow-ups waiting, giving compared with last year, team calls and cards, and which touches lead to gifts.
- **Weekly report:** the week's gifts, the thank-yous still owed and who sends each, and a copy-as-email summary.

Run it (Python 3, no installs):

```
python3 docket/build_docket.py --date 2026-12-12
open docket/docket.html
```

**What's real:** rules-based ranking over the four Raiser's Edge sample exports in `data/`, by donor ID only.

**What's simulated:**
- `docket/sample_mailchimp_INVENTED.csv`, which stands in for email opens.
- The contact-log role-to-person mapping, which needs confirming with staff.

**What's public:** `docket/zip_area_tier.csv` holds Census median income by ZIP, an area signal, not an individual one.

Rules, owners and next steps are in [docket/README.md](docket/README.md).

Approved changes live in browser storage for the demo. No live CRM, mailbox or journey writes.
