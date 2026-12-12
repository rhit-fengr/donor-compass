# Docket: a second brain for the development team

A friendlier view that sits beside Raiser's Edge. It reads the exports staff
already pull and gives each person one page instead of five-plus Raiser's Edge
tabs. Donor IDs only: nothing is sent and nothing is written back.

## Three tabs

1. **Today:** a schedule of the top 10 contacts for one person (Scott's are all
   phone calls), each with a suggested time and a one-line reason. Tap a row for
   the donor's full profile:
   - a "before you call" brief
   - last contact (date, channel, who) and first gift (date, channel)
   - giving history with appeals and thank-you status
   - every past contact and email
   - do-not-solicit and phone/email-on-file flags
   - a suggested ask in meals, a capacity score with its reasons, and talking points
   - an editable proposal and approval receipt for simulated CRM, history and welcome updates
2. **Dashboard:**
   - raised, gifts, donors and retention against the same date last year
   - follow-ups waiting: unthanked gifts, failed cards, tour requests not booked, open year-end pledges, first-time donors, quiet large donors
   - giving by month, team calls, meetings and cards this month
   - which touches turn into gifts (tours, calls, meetings)
   - a team activity feed
3. **Weekly report:**
   - who gave this week and how much, by appeal
   - every gift, plus the thank-yous still owed and who sends them, with a checkbox each
   - a "Copy as email" summary for leadership

## Who owns what (from the team)

| Tier | Owner | Rule |
|---|---|---|
| Large donors | **Scott** | best year or largest gift $2,500+, plus "could give more" prospects |
| Mid-tier | **Courtney** | $500–$2,499 |
| Smaller donors | **Lisa** | under $500, and **every failed monthly card (by email)** |

First observed gifts get a welcome email after history and opt-in checks. Flag $10K+ for Scott’s personal follow-up as well. For returning donors, prioritize personal calls at $10K+ and prompt thanks at $250+. Reserve handwritten notes for a verified preference and address. See the [review workflow](../outreach/INTEGRATION.md).

Contact-log staff roles are mapped to people in `ROLE_TO_PERSON` at the top of the
script (Donor Relations = Scott, Development Director = Courtney, Development
Coordinator = Lisa). Check this with the team and edit it if it's wrong.
## Run it

```
python3 docket/make_sample_mailchimp.py      # once: invented email-open data (see below)
python3 docket/build_docket.py --date 2026-12-12
```

Open `docket/docket.html`. A matching spreadsheet is written to
`docket/docket_<date>.csv`. Python 3 only, no installs.

**In:** `data/p2_constituents.csv`, `p2_gifts.csv`, `p2_contact_log.csv`
(swap in this week's Raiser's Edge exports with the same columns), plus
`docket/zip_area_tier.csv` and `docket/sample_mailchimp_INVENTED.csv`.

**Out:** `docket.html` (person tabs, filters, queue, donor detail, Book / Done /
Skip, notes, "Export today's decisions") and `docket_<date>.csv`.

## The rules (all in `RULES`, `PEOPLE`, `ROLE_TO_PERSON` and `PROOF` at the top of the script)

- **High:**
  - a failed card
  - an unthanked gift of $250+
  - a year-end pledge still open
  - a tour request not booked (last 120 days)
  - a first-time donor
  - a large donor ($5k+) who is quiet this year or just gave
  - a DAF donor ($1k+) quiet this year
  - "could give more"
- **Medium:**
  - a once-a-year donor near their usual date
  - a steady giver gone quiet
  - a monthly gift recently ended
  - a volunteer who hasn't given (tour invite)
- **Low:** gave last fiscal year, not yet this one
- **Channel:** Scott's agenda is phone calls. Others get a phone call for $1k+ when a phone is on file, an email for $250+, otherwise a card. A failed card is always an email. Each profile notes the last few touches, so the channel can be varied.
- **Left out of every agenda:** do-not-solicit donors, and anyone the team called, met or toured in the last 30 days.

**Capacity score (0–100):** built only from the donor's own record: best year or
largest gift, DAF or stock gifts, giving society, gala attendance, giving two
years running, volunteer hours and email opens. The ZIP's neighborhood tier is
also added. Every point shows on the card under "Why the score is…".

**Suggested ask:** a starting point for the conversation. Renewals are the best
year plus 10%. Upgrades are about twice the best year. Failed cards restart the
same monthly gift. Thank-yous, welcomes and tour invites get no ask.

**Proof points:** $1 = 5 meals (mcfoodbank.org), 96% to programs and 95 partner
agencies (from the development team).

## Data the food bank's rules keep out

The tool uses no individual home values, LinkedIn, car type, political
affiliation or other outside data about people. The food bank's donor-data rules
don't allow it yet. `zip_area_tier.csv` holds public Census median household
income by ZIP. It describes the neighborhood, not the person, and staff can edit it.

`sample_mailchimp_INVENTED.csv` is **made up**. It stands in for a Mailchimp
export keyed by constituent ID, to show the unified view (gave, volunteered,
opened 2 of 3 emails). Replace it with the real export when that link exists.

## What a person still decides

Who actually gets contacted, what to say and ask, and what gets recorded. Staff review the proposed edits and approve or reject them together. Only simulated destinations change.

**Proposed owner:** Scott (donor stewardship). He runs it each morning, and Courtney and Lisa use their own tabs.

## Next step: approved enrichment

Raiser's Edge's enterprise license can append home value, employer and giving to
other organizations. Once the food bank approves that, export those fields by
constituent ID and add them to the capacity score. Claude never looks anyone up itself.
