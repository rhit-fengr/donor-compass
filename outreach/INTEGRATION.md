# One review flow for Donor Compass

Docket is the entry point. Keep the existing Today, Dashboard and Weekly report views. The **After outreach** panel lives in the donor profile and the [practice page](index.html). Both use the same decision rules and review component.

## Run and verify

From the repository root, open docket/docket.html directly for the offline demo. For both views and optional AI drafting run:

```sh
python3 outreach/serve.py
```

Open [Docket](http://127.0.0.1:8765/docket/docket.html) and [practice cases](http://127.0.0.1:8765/outreach/). Use fake data only. The localhost server serves this repo, so keep credentials outside it. With ANTHROPIC_API_KEY and ANTHROPIC_MODEL set in the server environment, **Draft with Claude** requests a short CRM note through the [Messages API](https://platform.claude.com/docs/en/api/messages/create). Only an allowed outcome and template code leave the server. On unavailable credentials or failure the editable local draft remains. GitHub Pages cannot run the Python endpoint.

1. Lisa → C105856. Verify permission, first observed gift and no previous enrollment. Simulate the welcome email. Inspect the note, edit it and approve all three proposed updates. Reload and check the receipt. The welcome must not repeat.
2. Scott → choose an available call. Record a voicemail. The proposal contains one CRM activity. Reject it. No destination changes. The local attempt still prevents an immediate repeat.
3. In practice, try DEMO-5 for handwritten preference, DEMO-8 and DEMO-9 for the two restrictions and DEMO-11 for opt-out. Confirm no welcome on a blocked record. Use a new browser profile to start fresh.

## Proposed production architecture

```mermaid
flowchart TD
 R[CRM exports and authorized integrations] --> V[Validate IDs, permissions, owner and freshness]
 V --> D[Daily docket and weekly review]
 D --> G{Allowed and staff verified?}
 G -->|No| H[Hold with reason]
 G -->|Yes| O[Staff completes the outreach]
 O --> E[Capture actual outcome and source message ID]
 E --> P[Rules propose structured edits, Claude drafts the note]
 P --> A{Staff review exact proposal}
 A -->|Edit| P
 A -->|Reject| X[Keep outcome only]
 A -->|Approve| B[Recheck restrictions and version, then queue approved edits]
 B --> C[Raiser’s Edge action]
 B --> M[Email history when email actually sent]
 B --> W[Welcome follow-up only if opted in and new]
 C --> T[Per-system receipt or retry]
 M --> T
 W --> T
 T --> V
```

**Demo boundary.** Approval writes one local snapshot with simulated destination records. The AI can propose wording only. Code fixes donor, action, date and destinations. A recorded email is a completed activity, even if the subsequent data changes are rejected. Rejection leaves an unresolved reconciliation task for staff. The demo has no live writes or outgoing mail. Different browsers do not synchronize.

**Production adapters.** Deploy behind staff sign-in with an authenticated reviewer, minimal scopes, server-side OAuth, per-donor locking and a shared event store. Store each approved version with staff ID, time, original event, proposed fields and edited note. Use a unique source event ID plus destination as the idempotency key. On a stale version, changed restriction or pending reassignment stop for re-review. On partial failure show individual receipts and retry only unresolved changes. Reconcile ambiguous timeouts against the source system before repeating a write.

| Destination | Approved operation | Guard |
|---|---|---|
| [Raiser’s Edge NXT](https://developer.blackbaud.com/skyapi/support/changelog/renxt) | Create a constituent action through SKY using POST /constituent/v1/actions. Attach the approved note and retain the returned action ID. | Check tenant permissions, map action types and reconcile matching activity before creating. |
| Staff email history | Link an existing sent message ID from the authorized mailbox to the shared activity record. | Never manufacture a Sent item or send the email again. Campaign opens do not count as Scott’s email. |
| [Mailchimp](https://mailchimp.com/developer/marketing/api/customer-journeys/create-journey-step-action-trigger/) | Start a preconfigured follow-up journey after the first welcome email. Use the approved contact mapping on the server. | Recheck subscription, exclusions, prior enrollment and staff approval. Keep program impact and optional tour follow-ups separate from the initial welcome. Never resubscribe an opted-out person. |

## Where to make changes

| Responsibility | File |
|---|---|
| Gift selection, schedule and weekly report | docket/build_docket.py |
| Layout, cards, profile drawer | docket/template.html |
| Contact restrictions, preferred channel, cooldown, intro and welcome | outreach/routing.mjs |
| Editable preview, approval, rejection, local receipts | outreach/review.mjs |
| Server-side drafting with no customer identifiers | outreach/serve.py |
| Static JSON contract, mock cases | outreach/build.py and outreach/publish.mjs |

Use the proposed suggested_channel and review_status rather than the historical channel field. A null channel means hold. restriction distinguishes no_contact and no_solicitation. “Do not contact” stops all outreach. “Do not solicit” blocks asks and automated enrollment and routes other stewardship to review. Missing permissions are never consent. Record opt-outs immediately. Handwritten notes require a known mailing route and explicit preference. Never infer channel from age.

The first gift observed in the export may not be the lifetime first. Confirm history and consent before enrollment. The Docket uses its 90-day new-donor window. Weekly recommendations consider unthanked first observed gifts. One entry point cannot infer prior history from the other’s schedule. The shared activity log helps prevent duplicates.

## Rebuild after editing

```sh
python3 docket/build_docket.py --date 2026-12-12
python3 outreach/build.py
python3 docket/build_docket.py --date 2026-12-12
node --test outreach/test.mjs
```

The first command refreshes the daily CSV. The outreach build regenerates the pinned weekly fixture; the second docket build embeds the refreshed fixture and shared JavaScript into the offline HTML. When changing the approved fixture, review its ID-only contents and update the corresponding digest in outreach/build.py before rebuilding. Commit generated HTML, CSV and JSON with their sources. Keep the team’s GitHub Pages redirect unchanged.
