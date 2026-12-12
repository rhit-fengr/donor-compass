<#
  Packages a weekly outreach run for the Docket's "Outreach" tab.
  Writes <DocketDir>\outreach_data.js  (window.OUTREACH = {...}), loaded by docket.html.

  Donor IDs and totals only. Per-donor SYNTHETIC income is deliberately NOT exported:
  the Docket README says the food bank's donor-data rules don't allow individual income data.

  Usage: powershell -ExecutionPolicy Bypass -File Export-DocketData.ps1 -DocketDir .. [-Run 2026-12-14]
#>
param([Parameter(Mandatory)][string]$DocketDir, [string]$Run)
$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture
$runs = Join-Path $PSScriptRoot 'runs'
if (-not $Run) { $Run = (Get-ChildItem $runs -Directory | Sort-Object Name | Select-Object -Last 1).Name }
$d = Join-Path $runs $Run
function N($s) { if ([string]::IsNullOrWhiteSpace($s)) { 0 } else { [double]::Parse($s, $inv) } }
function Band($s) { if ($s -ge 65) {'High'} elseif ($s -ge 40) {'Medium'} else {'Low'} }

function Donor($r, $list) {
    $fyCols = @($r.PSObject.Properties.Name | Where-Object { $_ -match '^fy\d\d_(total|to_date)$' })
    $score = [int](N $r.behavior_score)
    [ordered]@{
        id = $r.constituent_id; list = $list; status = $r.contact_status; route = $r.route
        type = $r.constituent_type; zip = $r.zip
        lifetime = N $r.lifetime_since_2024; largest = N $r.largest_gift
        fyPrev2 = N $r.($fyCols[0]); fyPrev = N $r.($fyCols[1]); fyCur = N $r.($fyCols[2])
        gifts = [int](N $r.gift_count); first = $r.first_gift_date; last = $r.last_gift_date; lastAmt = N $r.last_gift_amount
        daysSince = [int](N $r.days_since_last_gift); cadence = $r.median_days_between; months = $r.usual_gift_months
        next = $r.next_gift_expected; timing = $r.timing_flag
        monthly = $r.monthly_status; monthlyAmt = N $r.monthly_amount; society = $r.giving_society_fy26
        lbs = [int](N $r.inkind_lbs); appeals = $r.top_appeals; events = $r.events_attended; vol = N $r.volunteer_hrs_12mo
        lastContact = $r.last_contact; lastContactDate = $r.last_contact_date
        zipPartners = [int](N $r.zip_partners); zipFamilies = [int](N $r.zip_families_per_week)
        score = $score; band = Band $score
        phone = $r.has_phone; email = $r.has_email; owner = $r.assigned_to
    }
}

$lists = [ordered]@{}
foreach ($pair in @(@('call','call_list.csv'), @('email','email_list.csv'), @('major','major_gifts_handoff.csv'))) {
    $rows = @(Import-Csv (Join-Path $d $pair[1]))
    # re-rank by behavior score within the same ordering rules (OK first, timing flag first)
    $lists[$pair[0]] = @($rows | ForEach-Object { Donor $_ $pair[0] } |
        Sort-Object @{e={$_.status -eq 'OK'};Descending=$true}, @{e={$_.timing -ne ''};Descending=$true}, @{e={$_.score};Descending=$true}, @{e={$_.lifetime};Descending=$true})
}
$profiles = @(Import-Csv (Join-Path $d 'donor_profiles.csv'))
$cardFailed = @($profiles | Where-Object monthly_status -eq 'Card failed' | ForEach-Object { Donor $_ 'card' } | Sort-Object @{e={$_.monthlyAmt};Descending=$true}, @{e={$_.daysSince};Descending=$true})
$excluded = @(Import-Csv (Join-Path $d 'excluded.csv') | ForEach-Object { [ordered]@{ id=$_.constituent_id; lifetime=N $_.lifetime_since_2024; reason=$_.reason } })


$obj = [ordered]@{
    meta = [ordered]@{ week = $Run; built = (Get-Date).ToString('yyyy-MM-dd HH:mm'); source = 'mcfb_outreach weekly run'
        rules = 'Call: lifetime giving since 2024 $10K-$50K. Email: under $10K. Over $50K: handed to assigned officer. Held back: gave in last 21 days, contacted in last 14 days, or no cash giving. Do-not-contact donors stay on their list, flagged, at the bottom.'
        score = 'Behavior score 0-100: recency, frequency, multi-year loyalty, monthly status, year-over-year trend, positive contacts, events, volunteer hours. No income data.' }
    lists = $lists; cardFailed = $cardFailed; excluded = $excluded
}
$json = $obj | ConvertTo-Json -Depth 6 -Compress
$json = $json.Replace('</', '<\/')
$out = Join-Path $DocketDir 'outreach_data.js'
[IO.File]::WriteAllText($out, "window.OUTREACH = $json;`n", [Text.UTF8Encoding]::new($false))
"Wrote $out ({0:N0} KB) from run $Run" -f ((Get-Item $out).Length / 1KB)
"lists: call {0}, email {1}, major {2}; card failed {3}; held back {4}" -f $lists.call.Count, $lists.email.Count, $lists.major.Count, $cardFailed.Count, $excluded.Count
