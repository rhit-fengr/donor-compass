# Project Guide — Donors to Call

**Suggested design, not a mandatory implementation specification.** Keep the team's existing implementation; adapt the suggestions below to the food bank's answers and the time remaining.

## 1. Problem and target user
MCFB's small Development team receives most gifts between mid-October and Christmas. Its part-time Donor Relations Coordinator works Tuesday–Thursday. Staff currently rely on Raiser's Edge exports and manual reports. Deliver a trustworthy, actionable weekly list of 15–25 donor IDs, with a recommended action and a clear evidence-based reason for each.

## 2. Questions to confirm with MCFB
- Which outcomes matter most: relationship stewardship, retention, recovering failed recurring gifts, first-time donor engagement, or fundraising revenue?
- Which signals deserve priority? How many calls, cards, emails and visits fit into a real week?
- What contact cooldown and outreach restrictions apply? Does do-not-solicit permit non-solicitation thank-you messages? Is a separate do-not-contact flag available?
- Is "last year but not this year" measured by fiscal year (July–June) or calendar year? How are pending gifts and recently mailed checks handled?
- How are conversations, promises, outcomes and follow-up dates recorded? Which export columns are actually available?
- Which staff member will own this workflow? Is a spreadsheet, email draft, or dashboard most practical?
- How will staff judge success after 30 or 90 days?

## 3. Input and data relationships
Read the four synthetic files from the [official data directory](https://github.com/Houston-Claude-Community/impact-labs-december-2026/tree/main/data), following its [data dictionary](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/data/README.md).

| File | Rows | Purpose |
|---|---:|---|
| p2_constituents.csv | 906 | Donor ID, ownership, preferences, giving and engagement summary |
| p2_gifts.csv | 3,021 | Gift history, amount, acknowledgment, appeal |
| p2_contact_log.csv | 675 | Staff touches and contact outcomes |
| p2_appeals.csv | 30 | Appeal codes and fiscal periods |

Join gifts and contact history on constituent_id; join gifts to appeals on appeal_code. Aggregate one-to-many rows before joining to avoid inflated totals. Validate identifiers, dates, required columns, and missing/duplicate records. Data ends December 8, 2026; flag stale exports and use an explicit as-of date. Treat first gift as first observed since January 2024, not proof of a lifetime first gift.

Observed synthetic-data baseline: 369 donors gave FY26 but not FY27 so far; 9 have failed monthly cards; 33 have do-not-solicit; 280 have no phone on file; 21 gift records are unacknowledged. These groups overlap. Verify them in code; do not hard-code counts.

## 4. Proposed minimum viable product
1. Load and validate exports.
2. Derive donor-level features (giving recency/frequency/amount, fiscal-year comparison, recurring status, acknowledgment status, volunteer participation, last contact and staff assignment).
3. Apply explicit eligibility rules and reason codes before ranking.
4. Generate one deduplicated list of 15–25 actionable donor IDs, respecting staff capacity and contact channel availability.
5. Use Claude to summarize the approved structured evidence into short explanations and suggested next actions; validate every output against the input IDs and facts.
6. Allow staff to review, change, defer, or reject recommendations, then export a spreadsheet or CSV.

Recommended output fields: rank, constituent_id, action_type, reason_code, one_line_reason, evidence_date, suggested_channel, assigned_role, suggested_day, review_status. No personal contact details. Tuesday–Thursday scheduling and capacity are configurable.

### Suggested policy (confirm with staff)
- Suppress solicitation for do-not-solicit donors; do not assume stewardship is permitted without confirmation.
- Suppress prohibited channels and respect confirmed contact cooldowns. Missing phone means no phone recommendation; never invent an address or phone number.
- Distinguish failed recurring payment from donor-requested cancellation. Verify any conflicting payment/contact history.
- Prioritize time-sensitive obligations, such as failed payments and unacknowledged gifts, alongside relationship stewardship and lapsed giving. Avoid ranking purely by donation amount.
- Use transparent, configurable deterministic scoring (e.g., urgency, retention, giving history, engagement, timing). The score is a priority score, not a probability or expected donation.
- Claude must not fabricate evidence, eligibility, gift amounts or personal details. Do not train a predictive model from the limited contact history.

## 5. Privacy and integration boundaries
- Sample or invented data only in the hackathon; no external lookups of real donors.
- Project works beside Raiser's Edge. No live feed, no writeback, no automatic messages, payments or donor contact.
- Before sending anything to Claude, allowlist only approved donor IDs and de-identified giving/engagement features. Exclude names, addresses, contact details, raw checks and bank/card data, unreviewed free text and neighbor/household records.
- Human approval is mandatory; review names and actual contact details only within the staff's authorized system.
- Never commit API keys or real personal data. Keep production donor records out of this public repository.

## 6. Relationships to other challenge tracks
- **Problem 4B (mailed checks): direct upstream relationship.** Shares constituent_id and the appeal-code workflow. An approved check match may eventually become a gift in Raiser's Edge; a fresh export can prevent a stale solicitation recommendation and trigger appropriate stewardship. No automatic posting or live dependency. Agree on a minimal handoff: donor ID, approved gift date/amount, appeal code, review status. No raw check data.
- **Problem 4A (monthly partner reports): indirect relationship.** Reviewed aggregate impact figures could support accurate stewardship messaging. Never attribute a specific donation to a specific household without verified accounting.
- **Problems 1 and 3 (near-date food and partner ordering): indirect relationship.** Approved aggregate supply, demand and distribution metrics may provide context for fundraising. No direct donor-level join exists. These are future enhancements, not required for today's MVP.

## 7. Suggested five-person collaboration
Existing work takes precedence. Confirm ownership with each teammate; avoid changing the same files simultaneously.

| Role | Suggested responsibility | Example branch |
|---|---|---|
| 1 | Data import, joins, validation, privacy | feature/data |
| 2 | Ranking, eligibility, reason codes, tests | feature/ranking |
| 3 | Claude integration and grounded explanations | feature/ai |
| 4 | User interface, human review, export | feature/ui |
| 5 | Integration, acceptance tests, documentation, demo | feature/integration |

Keep main demo-ready. Pull the latest main, use feature branches, make small commits and review PRs before merging. Agree on the output contract early. These are suggestions, not assigned roles or pre-created branches.

## 8. Acceptance checks
- Import all four exports and show the input row counts and data freshness.
- Correct joins without duplicated gift totals; output has unique donor IDs and respects 15–25 capacity (or fewer if insufficient eligible donors).
- Test do-not-solicit, missing phone, recent contact, ended vs. failed monthly gifts, first observed gift, pending acknowledgment, and stale data.
- Every recommendation has a traceable reason and no prohibited data or hallucinated facts.
- Staff can approve, reject or defer; reviewed list exports successfully. No automatic messages or database writes.
- Document missing fields, assumptions, failures and what is real vs. simulated.

## 9. Demo and submission
Impact, Works, Scale, Innovation are equally scored; Impact breaks ties. Show one end-to-end path rather than a large untested feature set.

90-second video: 10s team/problem, 20s current staff pain, 45s working demo from CSV to approved list, 15s Claude's role and privacy controls, then a brief next step (adjust timings to stay within 90–120 seconds). Use the [official submission form](https://forms.gle/TWQzDJJZhM32Wtwo8) by 3:30 PM Central on Dec 12, 2026. Include public repo, team members, owner, setup instructions, what's real vs. simulated, and demo video link. A credible future pilot can measure time saved, follow-up completion, staff acceptance and retention, not claim unmeasured revenue gains.

Reference: [Official Problem 2 brief](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/problems/2-donors-to-call.md), [judging](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/JUDGING.md), [submission requirements](https://github.com/Houston-Claude-Community/impact-labs-december-2026/blob/main/SUBMITTING.md).
