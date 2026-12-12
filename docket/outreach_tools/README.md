# Outreach tab tools

Windows PowerShell scripts that build the weekly outreach lists and feed the
Docket's **Outreach** tab. No installs needed. Donor IDs and totals only.

Run from this folder:

```
# 1. Build this week's lists from the Raiser's Edge exports
#    (needs p2_constituents.csv, p2_gifts.csv, p2_contact_log.csv,
#     shared_partners.csv, shared_distribution_calendar.csv, shared_zip_codes.csv)
powershell -ExecutionPolicy Bypass -File Build-WeeklyOutreach.ps1 -DataDir <export folder>

# 2. Package the latest run as ..\outreach_data.js
powershell -ExecutionPolicy Bypass -File Export-DocketData.ps1 -DocketDir ..

# 3. Only needed after template.html is replaced: re-add the Outreach tab
powershell -ExecutionPolicy Bypass -File Install-DocketTabs.ps1 -DocketDir ..
```

`Install-DocketTabs.ps1` patches `template.html` and `docket.html` between
`OUTREACH-SECTIONS` / `OUTREACH-SCRIPT` markers. It's safe to re-run, and
`-Uninstall` removes the tab. Run output goes to `runs/`, which isn't committed.
