# Donor Compass

**Team:** Donor Compass project team
**Problem:** [Donors to Call (Problem 2)](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/problems/2-donors-to-call.md)
**Built at:** Houston Claude Code Impact Lab, December 12, 2026
**Video:** https://drive.google.com/file/d/1ECWDm15cHlBaHzetDEJn9o5uhaPF7roA/view?usp=sharing

## In one line

Donor Compass helps Montgomery County Food Bank’s Development team turn Raiser's Edge exports into a prioritized list of donor follow-ups that staff can review before acting.

## Who it's for

The primary user is the food bank’s CEO, Donor Relations Director, and Donor Relations Coordinator. During the year-end rush, the team has to piece together gifts, contact history, and outstanding thank-yous from separate reports. Donor Compass puts the suggested next action and the records behind it on one screen. The challenge asks for a manageable 15–25 follow-ups per week; the weekly plan selects 20 unique donor IDs across the team, subject to staff validation.

## What it does

**Today** shows a daily briefing and suggested calls, emails, or cards, with a reason for each recommendation. A donor profile shows the sample gift and contact history behind that recommendation and lets staff record an outcome and copy a note. **Outreach** includes a 20-donor team-wide priority queue, workday-aware scheduling with due dates, and a separate ranked candidate pool. **Dashboard** summarizes giving and follow-ups, while **Weekly report** shows gifts and thank-yous that still need review. Nothing is sent or written back automatically.

## How to try it

1. Open the [live Donor Compass demo](https://rhit-fengr.github.io/donor-compass/docket/docket.html). No sign-in or setup is needed for the sample.
2. In **Today**, select a staff view and open a donor ID. Read the reason for the suggested contact and check it against the sample history.
3. Open **Outreach**, select a weekly recommendation, verify permission, record a simulated contact outcome, then review and approve or reject the proposed updates. The candidate pool is separate. Contact records and approval receipts remain in that browser. The daily docket and weekly plan overlap; do not add their totals.

To rebuild from the repository root with Python 3:

```sh
python3 docket/build_docket.py --date 2026-12-12
```

Open `docket/docket.html` in a browser. The build also writes `docket/docket_2026-12-12.csv`. See the [implementation README](docket/README.md) and [integration guide](outreach/INTEGRATION.md) for inputs, weekly queue rebuilding and tests.

## What's real and what's faked

**Works today:**
- The December 12, 2026 snapshot contains 20 distinct weekly recommendations. Scheduling respects staff workdays and daily capacity. Held or unscheduled items remain visible for review.
- A deterministic Python build reads sample exports, joins records by donor ID, and generates the static dashboard and a draft CSV.
- Staff can verify permissions, record outcomes locally, edit a proposal, and approve or reject simulated CRM, email-history and welcome-sequence updates. The demo neither contacts donors nor changes Raiser's Edge.
- The displayed dashboard summaries come from the sample data. The contact-to-gift chart is descriptive and uses unequal follow-up windows; it does not measure fundraising uplift or prove one channel works better.

**Faked or stubbed for the demo:**
- Email engagement and age/gender values are invented and do not determine outreach channels or capacity scores. Proposed assignments, suggested asks and contact rules require staff validation.
- There is no live Claude inference, Raiser's Edge or Mailchimp integration, shared decision history, or automatic outreach in the published static demo. Optional local Claude-assisted drafting is documented in the [integration guide](outreach/INTEGRATION.md).

**Data:** The [organizer's synthetic sample exports](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/data/README.md#problem-2) are in [`data/`](data/). The generated email and demographic samples are in [`docket/`](docket/). The ZIP-level Census sample is an area-level statistic, not an individual donor attribute. Never put real donor exports into the public repository or GitHub Pages build.

## How it works

[`docket/build_docket.py`](docket/build_docket.py) joins donor, gift, and contact records by constituent ID. It uses explicit rules to flag follow-ups, select suggested actions, and explain why each appears. Claude Code helped build the prototype; the published app runs on the generated HTML and browser-local state, not on model calls.

## What the food bank would need to use this

The Donor Relations Coordinator (or a Development staff member designated by the food bank) would run the tool from approved Raiser's Edge constituent, gift, and contact exports. Start with a weekly refresh and have staff review the resulting list before contacting anyone. The team would need to confirm export columns, who owns each queue, weekly capacity, contact restrictions, and what data is permitted. Use an approved private environment for any real data. Staff would still approve outreach and record outcomes in Raiser's Edge themselves.

## What we'd build next

1. Validate the weekly queue with Development staff: agree on capacity, distinguish monetary lapse from in-kind giving, and flag ambiguous thank-you matches instead of sending another card.
2. Validate the simulated approval workflow with staff and establish a secure shared decision history before production integration.

## Team

- [Amina Blyden-Guillory / @studiovessel](https://github.com/studiovessel) — Docket workflow and Donor Compass interface.
- Mohammad Mia — staff-approved outreach prototype, integrated in [PR #2](https://github.com/rhit-fengr/donor-compass/pull/2).
- [Neva Gezicioglu / @nevaelif07](https://github.com/nevaelif07) — contributed UI and data improvements.
- [Fahaad Potrik/ @mfpotrik](https://github.com/mfpotrik) — spoke with food bank staff to identify and confirm their practical workflow needs.
- [Ruixin Feng/ @rhit-fengr](https://github.com/rhit-fengr) — repository setup and demo handoff, merge repositories.

[Project guide](PROJECT_GUIDE.md) · [Implementation notes](docket/README.md) · [Judging](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/JUDGING.md) · [Submission instructions](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/SUBMITTING.md)
