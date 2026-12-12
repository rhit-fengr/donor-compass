# Donor Compass outreach feed

For frontend design, start with [the weekly JSON](v1/queue.json), [the team docket](v1/docket.json) and [eight routing examples](v1/scenarios.json). These are static fixtures with invented IDs. No key, database or live system is required. The weekly queue comes from the [four Problem 2 exports](https://github.com/Houston-Claude-Community/impact-labs-december-2026/tree/63eb55d12ff53873a324da889d8c2a4e170dfb4d/data). The practice cases are deliberately constructed to demonstrate missing fields.

## Try the interface

From the repository root, run `python3 -m http.server 8765 --bind 127.0.0.1` and open [the review page](http://127.0.0.1:8765/outreach/). Choose **Practice channel decisions → DEMO-2**. Confirm the mock checks, mark the introduction used and record the simulated email. Refresh and return to that ID. Set the date to December 22. The hold ends, but the introductory paragraph remains suppressed. No message is sent. The date control only simulates elapsed time. The donor snapshot stays fixed.

## Frontend handoff

Copy the v1 folder into your site's public/outreach directory, or serve outreach from the repo root. Import routing.mjs as a module in the app. Avoid a runtime dependency on GitHub raw URLs.

```js
import { route, record } from './outreach/routing.mjs';
const response = await fetch('/outreach/v1/queue.json');
if (!response.ok) throw Error('Queue unavailable');
const { queue, as_of } = await response.json();
const dailyTen = queue.filter(r => r.assigned_role === 'Scott').slice(0, 10);
const ledger = []; // Replace with your stored events.
const cards = dailyTen.map(r => ({...r, ...route(r, ledger, as_of)}));
```

Use constituent_id as the stable key. A channel of null means hold. Display review_status, channel_reason, one_line_reason, last_contact and the separate CRM assignment. A missing restriction or history value is unknown. Show a verification step. Never treat a suggested channel as authorization. The fixture omits donor names, phone numbers, raw notes, addresses and actual message content. Dates use YYYY-MM-DD. Gift amounts are USD. For a failed payment, amount is the last observed eligible gift, not a balance due.

Run `python3 outreach/build.py` with Python 3.9+ and Node 18+ to regenerate. Alternatively pass a local data directory as the first argument. Checksums enforce the pinned demo inputs. Run `node --test outreach/test.mjs`. Do not use this public build for private exports.

## Using the existing team docket

Read `v1/docket.json` and iterate its `docket` array instead of the weekly queue if you want all 30 existing ranked rows. Join by constituent_id. Keep the original owner, rank and channel for comparison. Use suggested_channel and review_status for the review action. A missing postal confirmation or recent contact can put a row on hold. last_campaign is the latest invented Mailchimp send through December 8. It never proves Scott sent an introduction. The team list is dated December 12. The two lists are alternative views that can overlap, so do not concatenate them. Never use a raw CSV channel as permission.

## Proposed staff rules

- The December 8, 2026 snapshot filters future activity, excludes event registrations and zero-dollar gifts, joins appeals by code, groups by constituent and separates CRM ownership from proposed responsibility. Acknowledgments after the snapshot date do not count yet. First observed means since January 2024.
- Hold solicitation restrictions, discontinued monthly gifts and contacts within 14 days. Exclude apparent card fixes for manual reconciliation. Prioritize outstanding $10K thanks, unresolved failed cards and other missing acknowledgments. Reserve up to four of 20 slots for fiscal-year renewal reviews when possible, prioritizing major individual renewals and then anniversary proximity. Rotate Tuesday–Thursday per owner. The weekly queue is separate from the daily $250 gift alert. Staff should reconcile new gifts before working it.
- Lisa reviews failed cards first. The team docket’s assigned owner takes precedence for overlapping IDs. Otherwise use best fiscal year or largest gift. Scott handles $2,500+, Courtney $500–$2,499 and Lisa under $500. Confirm all thresholds, holds and conflicting assignments with Development.
- Restrictions override all other signals. Use a stated preference only when available and unblocked. Otherwise hold that preference for review. Ask donors whether they prefer a call, email or handwritten note. Age alone never sets a channel.
- For payment assistance Lisa uses email only when available and permitted. Otherwise hold for staff. Never ask for card details. Default to a personal call for $10K+ gifts and major renewals. For $250+ thank within 48 hours by call or personal note. Prefer a verified handwritten note for other $100+ gifts, first observed gifts and confirmed new monthly gifts. Otherwise suggest email, then phone, then a postal note if appropriate. No postal route or new-monthly flag is inferred from the official sample.
- For Scott, use the approved introduction only if complete history explicitly confirms no email and no intro. A prior email by any staff member, an unknown history or a previous introduction suppresses it. Track the date of actual contact separately from drafts, approval and whether the intro was used. The template key is a selector for staff, not a generated email.

## Architecture and ownership

```mermaid
flowchart TD
  R[Raiser’s Edge gift, contact, appeal and constituent exports] --> V[Private import and validation]
  M[Mailchimp opt-outs and campaign activity] -. optional .-> V
  H[VolunteerHub attendance report] -. optional .-> V
  E[Staff mailbox sent history or verified manual log] -. required for email certainty .-> V
  V --> X[Staff resolve unmatched IDs, permissions and duplicate records]
  X --> Q[One recommendation per ID plus reason and owner]
  L[Shared contact ledger] --> Q
  Q --> D[Scott, Courtney or Lisa checks history and channel]
  D -->|Hold| F[Reconcile or defer]
  D -->|Approve| C[Staff use normal phone, mailbox or postal workflow]
  C --> T[Record completed touch, channel, template and follow-up]
  T --> L
  T --> A[Staff manually log action in Raiser’s Edge]
  A --> R
```

**Current prototype.** The four synthetic exports, the team’s dated docket, simulated Mailchimp sends and browser-local event log are implemented. Different devices do not share state. No external AI calls, real contact, live synchronization or CRM writes occur.

**Production design.** Use a private authenticated service. Keep contact details and source IDs in a protected crosswalk. Import snapshots with timestamps, reject ambiguous matches, show stale data and require a fresh check before acting. Reconcile the three records staff need most: prior direct emails, channel restrictions and ownership. A marketing open is not a personal email. Keep unsubscribes separate by scope. Store staff ID, donor ID, channel, timestamp, outcome, template version, unique source event ID and next due date. Use a unique event constraint, per-donor claim and version check before approval. Re-read the latest ledger before outreach so two staff cannot both use the first introduction. Staff enter outcomes into Raiser’s Edge manually.

## Access checklist for administrators

| Provider | Practical access and role |
|---|---|
| [Blackbaud SKY](https://developer.blackbaud.com/skyapi/docs/getting-started) | Start with staff exports. For automation, register an app, obtain an API subscription key, connect it through an authorized admin and authorize a permitted user via OAuth. Check action, gift and constituent access in their environment. |
| [Mailchimp](https://mailchimp.com/developer/marketing/api-concepts/authentication/) | Have an authorized account user provide a server-side API key for an internal integration or authorize OAuth. Reconcile opt-outs and activity, with no sending. |
| [VolunteerHub](https://volunteerhub.com/pricing) | Start with authorized reporting. Confirm export and integration features in the organization's plan. Map IDs privately. |
| [LinkedIn profile](https://learn.microsoft.com/en-us/linkedin/shared/integrations/people/profile-api) and [connections](https://learn.microsoft.com/en-us/linkedin/shared/integrations/people/connections-api) | Restricted developer permissions and member consent apply. No assumed access to mutual connections. Use manual review outside the event. |
| [Census ACS](https://www.census.gov/data/developers/data-sets/acs-5year/2024.html) | Request a Census API key for queries or download summary tables. Aggregate planning only. |
| [MCAD](https://mcad-tx.org/appraisal-data-exports) and [ATTOM](https://api.developer.attomdata.com/docs) | County files are public downloads. ATTOM offers licensed API access. Neither is needed for this feed. |
| [Nonprofit Explorer](https://projects.propublica.org/nonprofits/api) | Public organization search and filings for future institutional research. Verify filing year and recipient. |
