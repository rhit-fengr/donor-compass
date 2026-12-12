<#
  MCFB weekly donor outreach builder (IDs and totals only - no names, no neighbor/client records).

  Usage:
    powershell -ExecutionPolicy Bypass -File Build-WeeklyOutreach.ps1 `
        -DataDir <folder with the p2_ and shared_ CSV exports> [-RunDate 2026-12-14]

  Output: <script dir>\runs\<Monday date>\
    call_list.csv          10K-50K lifetime donors to phone (ranked by propensity)
    email_list.csv         under-10K donors to email (ranked by propensity)
    major_gifts_handoff.csv over-50K donors - routed to assigned officer, not the queue
    donor_profiles.csv     full per-ID giving profile for every donor (contact_status column)
    do_not_contact.csv     donors who asked not to be contacted (also flagged at bottom of each list)
    partner_summary.csv    partner agency records by partner ID (capacity, schedule, cancellations)
    excluded.csv           IDs held back this week and why
    summary.md             one-page readout
#>
param(
    [Parameter(Mandatory)] [string] $DataDir,
    [datetime] $RunDate = (Get-Date).Date,
    [int] $RecentContactDays = 14,   # don't re-contact anyone touched in this window
    [int] $RecentGiftDays    = 21    # just gave -> thank, don't ask
)
$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture

# Anchor the run to the Monday of the week that RunDate falls in (or the next Monday if weekend).
$dow = [int]$RunDate.DayOfWeek
$monday = if ($dow -eq 0) { $RunDate.AddDays(1) } elseif ($dow -eq 6) { $RunDate.AddDays(2) } else { $RunDate.AddDays(1 - $dow) }
$outDir = Join-Path $PSScriptRoot ("runs\" + $monday.ToString('yyyy-MM-dd'))
New-Item -ItemType Directory -Force $outDir | Out-Null

function D([string]$s) { if ([string]::IsNullOrWhiteSpace($s)) { $null } else { [datetime]::ParseExact($s, 'yyyy-MM-dd', $inv) } }
function N([string]$s) { if ([string]::IsNullOrWhiteSpace($s)) { 0.0 } else { [double]::Parse($s, $inv) } }
function FY([datetime]$d) { if ($d.Month -ge 7) { $d.Year + 1 } else { $d.Year } }   # MCFB FY starts Jul 1 (per appeals file)

$cons     = Import-Csv (Join-Path $DataDir 'p2_constituents.csv')
$gifts    = Import-Csv (Join-Path $DataDir 'p2_gifts.csv')
$log      = Import-Csv (Join-Path $DataDir 'p2_contact_log.csv')
$partners = Import-Csv (Join-Path $DataDir 'shared_partners.csv')
$cal      = Import-Csv (Join-Path $DataDir 'shared_distribution_calendar.csv')
$zips     = Import-Csv (Join-Path $DataDir 'shared_zip_codes.csv')

$serviceZip = @{}; $zips | ForEach-Object { $serviceZip[$_.zip] = $_.town }
$curFY = FY $monday

# ---------- Partner agency records by partner ID (agency-level only) ----------
$weekEnd = $monday.AddDays(6)
$calByPartner = $cal | Group-Object partner_id -AsHashTable -AsString

# ---------- Optional SYNTHETIC supplements (made-up practice data; columns prefixed synth_) ----------
$synDir = Join-Path $PSScriptRoot 'synthetic'
$synIncome = @{}; $synOrdersBy = @{}; $synInventory = @(); $synReport = @()
if (Test-Path (Join-Path $synDir 'SYNTHETIC_donor_income.csv')) {
    Import-Csv (Join-Path $synDir 'SYNTHETIC_donor_income.csv') | ForEach-Object { $synIncome[$_.constituent_id] = $_ }
    $synOrdersBy  = Import-Csv (Join-Path $synDir 'SYNTHETIC_partner_orders.csv') | Group-Object partner_id -AsHashTable -AsString
    $synInventory = @(Import-Csv (Join-Path $synDir 'SYNTHETIC_inventory.csv'))
    $synReport    = @(Import-Csv (Join-Path $synDir 'SYNTHETIC_mcfb_report.csv'))
}
$partnerRows = foreach ($p in $partners) {
    $ev = @($calByPartner[$p.partner_id])
    $ev = @($ev | Where-Object { $_ })
    $wk = @($ev | Where-Object { $d = D $_.date; $d -ge $monday -and $d -le $weekEnd })
    $ord = @($synOrdersBy[$p.partner_id] | Where-Object { $_ })
    [pscustomobject]@{
        partner_id               = $p.partner_id
        type                     = $p.type
        zip                      = $p.zip
        town                     = $p.town
        families_per_week        = [int](N $p.families_per_week)
        usual_order_days         = $p.usual_order_days
        distribution_days        = $p.distribution_days
        gets_food_by             = $p.gets_food_by
        cold_storage_pallets     = $p.cold_storage_pallets
        dry_storage_pallets      = $p.dry_storage_pallets
        can_take_same_day_offer  = $p.can_take_same_day_offer
        reports_monthly_by       = $p.reports_monthly_by
        scheduled_dists_calendar = $ev.Count
        scheduled_dists_this_week= $wk.Count
        cancelled_calendar       = @($ev | Where-Object cancelled -eq 'yes').Count
        cancel_reasons           = (@($ev | Where-Object cancelled -eq 'yes' | ForEach-Object cancel_reason | Sort-Object -Unique) -join '; ')
        expected_hh_this_week    = ($wk | Where-Object cancelled -ne 'yes' | ForEach-Object { N $_.expected_households } | Measure-Object -Sum).Sum
        synth_orders_12wk        = $ord.Count
        synth_lbs_12wk           = ($ord | ForEach-Object { N $_.total_lbs } | Measure-Object -Sum).Sum
        synth_avg_lbs_per_order  = if ($ord.Count) { [math]::Round((($ord | ForEach-Object { N $_.total_lbs } | Measure-Object -Average).Average)) } else { 0 }
        synth_last_order_date    = ($ord | ForEach-Object order_date | Sort-Object | Select-Object -Last 1)
        synth_partial_fills      = @($ord | Where-Object status -eq 'Partially filled').Count
    }
}
$partnerRows | Sort-Object partner_id | Export-Csv (Join-Path $outDir 'partner_summary.csv') -NoTypeInformation

# ZIP-level impact rollup (aggregate counts only) for donor talking points
$zipImpact = @{}
$partnerRows | Group-Object zip | ForEach-Object {
    $zipImpact[$_.Name] = [pscustomobject]@{
        partners = $_.Count
        families_per_week = ($_.Group | Measure-Object families_per_week -Sum).Sum
    }
}

# ---------- Gift + contact history per ID ----------
$giftsBy = $gifts | Group-Object constituent_id -AsHashTable -AsString
$logBy   = $log   | Group-Object constituent_id -AsHashTable -AsString
$positiveOutcomes = 'Will give at year end','Interested in Backpack program','Asked for a tour','Good conversation','Updated card'

$profiles = foreach ($c in $cons) {
    $gs = @($giftsBy[$c.constituent_id] | Where-Object { $_ } | Sort-Object gift_date)
    $cash = @($gs | Where-Object { $_.payment_method -ne 'In-kind' })
    $lbs  = ($gs | Where-Object { $_.gift_type -match '(\d+) lb' } | ForEach-Object { [int]([regex]::Match($_.gift_type,'(\d+) lb').Groups[1].Value) } | Measure-Object -Sum).Sum

    $fySum = @{}; foreach ($x in $cash) { $f = FY (D $x.gift_date); $fySum[$f] = $fySum[$f] + (N $x.amount) }
    $fyPrev2 = [double]$fySum[$curFY-2]; $fyPrev = [double]$fySum[$curFY-1]; $fyCur = [double]$fySum[$curFY]

    # cadence: median days between gifts, usual giving months
    $dates = @($gs | ForEach-Object { D $_.gift_date })
    $gaps = for ($i=1; $i -lt $dates.Count; $i++) { ($dates[$i]-$dates[$i-1]).TotalDays }
    $gaps = @($gaps | Sort-Object)
    $medGap = if ($gaps.Count) { [math]::Round($gaps[[int][math]::Floor(($gaps.Count-1)/2)]) } else { $null }
    $months = ($dates | ForEach-Object { $_.ToString('MMM', $inv) } | Group-Object | Sort-Object Count -Desc | Select-Object -First 3 | ForEach-Object Name) -join ','
    $last = D $c.last_gift_date
    $daysSince = if ($last) { [int]($monday - $last).TotalDays } else { 9999 }
    $nextExpected = if ($last -and $medGap) { $last.AddDays($medGap) } else { $null }

    $contacts = @($logBy[$c.constituent_id] | Where-Object { $_ } | Sort-Object date)
    $lastContact = if ($contacts.Count) { $contacts[-1] } else { $null }
    $posContacts = @($contacts | Where-Object { $_.outcome -in $positiveOutcomes }).Count
    $events = if ($c.events_attended) { ($c.events_attended -split ';').Count } else { 0 }
    $volHrs = N $c.volunteer_hours_last_12_mo

    # ---------- Propensity (0-100) from giving behavior + engagement ----------
    $s = 0
    $s += if ($daysSince -le 90) {25} elseif ($daysSince -le 180) {18} elseif ($daysSince -le 365) {10} elseif ($daysSince -le 730) {4} else {0}
    $s += [math]::Min([int]$c.gift_count, 12) / 12 * 15
    $s += 5 * (@($c.gave_fy25, $c.gave_fy26, $c.gave_fy27_so_far) -eq 'yes').Count          # multi-year loyalty, max 15
    $s += switch ($c.monthly_status) { 'Active' {15} 'Card failed' {6} default {0} }
    $s += if ($fyPrev2 -gt 0 -and $fyPrev -ge $fyPrev2) {10} elseif ($fyPrev2 -eq 0 -and $fyPrev -gt 0) {6} else {0}  # trend
    $s += [math]::Min($posContacts * 4, 8)
    $s += [math]::Min($events * 2, 6)
    $s += if ($volHrs -ge 20) {6} elseif ($volHrs -gt 0) {3} else {0}
    $behaviorScore = [math]::Min([math]::Round($s), 100)   # giving + engagement only, no synthetic income
    # Capacity (SYNTHETIC income): headroom between what they could give and what they gave last FY
    $si = $synIncome[$c.constituent_id]
    $capacity = if ($si) { N $si.est_annual_giving_capacity } else { 0 }
    $headroom = if ($capacity -gt 0) { [math]::Max($capacity - [math]::Max($fyPrev, $fyCur), 0) } else { 0 }
    if ($capacity -gt 0) {
        $ratio = [math]::Max($fyPrev, $fyCur) / $capacity
        $s += if ($ratio -lt 0.25) {10} elseif ($ratio -lt 0.6) {6} elseif ($ratio -lt 1) {3} else {0}
    }
    $s = [math]::Min([math]::Round($s), 100)
    $band = if ($s -ge 65) {'High'} elseif ($s -ge 40) {'Medium'} else {'Low'}

    $due = if ($c.monthly_status -eq 'Active') {''}   # auto-charges; cadence isn't an ask signal
           elseif ($c.monthly_status -eq 'Card failed') {'Card failed - recover'}
           elseif ($nextExpected -and $nextExpected -le $monday.AddDays(14) -and $c.gave_fy27_so_far -ne 'yes') {'Due/overdue'}
           elseif ($nextExpected -and $nextExpected -le $monday.AddDays(14)) {'Due soon'} else {''}

    $lifetime = N $c.lifetime_giving_since_2024
    $zi = $zipImpact[$c.zip]
    [pscustomobject]@{
        constituent_id        = $c.constituent_id
        constituent_type      = $c.constituent_type
        zip                   = $c.zip
        in_service_area       = [bool]$serviceZip[$c.zip]
        lifetime_since_2024   = $lifetime
        largest_gift          = N $c.largest_gift
        gift_count            = [int]$c.gift_count
        first_gift_date       = $c.first_gift_date
        last_gift_date        = $c.last_gift_date
        last_gift_amount      = N $c.last_gift_amount
        days_since_last_gift  = $daysSince
        median_days_between   = $medGap
        usual_gift_months     = $months
        next_gift_expected    = if ($nextExpected) { $nextExpected.ToString('yyyy-MM-dd') } else { '' }
        timing_flag           = $due
        ("fy{0}_total" -f ($curFY-2-2000)) = $fyPrev2
        ("fy{0}_total" -f ($curFY-1-2000)) = $fyPrev
        ("fy{0}_to_date" -f ($curFY-2000)) = $fyCur
        monthly_status        = $c.monthly_status
        monthly_amount        = N $c.monthly_amount
        giving_society_fy26   = $c.giving_society_fy26
        inkind_lbs            = [int]$lbs
        top_appeals           = (($gs | Group-Object appeal_code | Sort-Object Count -Desc | Select-Object -First 3 | ForEach-Object Name) -join ',')
        events_attended       = $c.events_attended
        volunteer_hrs_12mo    = $volHrs
        last_contact_date     = if ($lastContact) { $lastContact.date } else { '' }
        last_contact          = if ($lastContact) { "$($lastContact.contact_type): $($lastContact.outcome)" } else { '' }
        zip_partners          = if ($zi) { $zi.partners } else { 0 }
        zip_families_per_week = if ($zi) { $zi.families_per_week } else { 0 }
        synth_income_metric   = if ($si) { $si.income_metric } else { '' }
        synth_income_value    = if ($si) { N $si.income_value } else { $null }
        synth_annual_capacity = $capacity
        synth_upgrade_headroom= $headroom
        synth_employer_match  = if ($si) { $si.employer_match_eligible } else { '' }
        behavior_score        = $behaviorScore
        propensity_score      = $s
        propensity_band       = $band
        has_phone             = $c.has_phone
        has_email             = $c.has_email
        assigned_to           = $c.assigned_to
        do_not_solicit        = $c.do_not_solicit
    }
}

# ---------- Routing ----------
# Do-not-contact donors stay ON their tier's list, clearly flagged and sorted to the bottom.
$DNC = 'DO NOT CONTACT - donor request'
$excluded = New-Object System.Collections.Generic.List[object]
$call  = New-Object System.Collections.Generic.List[object]
$email = New-Object System.Collections.Generic.List[object]
$major = New-Object System.Collections.Generic.List[object]
$propNames = @($profiles[0].PSObject.Properties.Name | Where-Object { $_ -ne 'constituent_id' })
function Tag($p, $status, $route) {
    $p | Select-Object (@('constituent_id', @{n='contact_status';e={$status}}, @{n='route';e={$route}}) + $propNames)
}

foreach ($p in $profiles) {
    $isDnc = $p.do_not_solicit -eq 'yes'
    if (-not $isDnc) {
        $reason = $null
        if ($p.lifetime_since_2024 -le 0) { $reason = 'No cash giving on record' }
        elseif ($p.last_contact_date -and ($monday - (D $p.last_contact_date)).TotalDays -le $RecentContactDays) { $reason = "Contacted within $RecentContactDays days" }
        elseif ($p.days_since_last_gift -le $RecentGiftDays) { $reason = "Gave within $RecentGiftDays days - thank, don't ask" }
        if ($reason) { $excluded.Add([pscustomobject]@{ constituent_id=$p.constituent_id; lifetime_since_2024=$p.lifetime_since_2024; reason=$reason }); continue }
    }

    if ($p.lifetime_since_2024 -gt 50000) {
        $route = if ($isDnc) { 'DO NOT CONTACT' } else { 'Major gift - assigned officer' }
        $major.Add((Tag $p ($(if ($isDnc) {$DNC} else {'OK'})) $route))
    }
    elseif ($p.lifetime_since_2024 -gt 10000) {
        $route = if ($isDnc) {'DO NOT CONTACT'} elseif ($p.has_phone -eq 'yes') {'Call'} elseif ($p.has_email -eq 'yes') {'Call tier - no phone: email to book a call'} else {'Call tier - no phone/email: mail'}
        $call.Add((Tag $p ($(if ($isDnc) {$DNC} else {'OK'})) $route))
    }
    else {
        $route = if ($isDnc) {'DO NOT CONTACT'}
                 elseif ($p.has_email -ne 'yes') {'Email tier - no email: mail'}
                 elseif ($p.monthly_status -eq 'Active') {'Email - monthly donor: stewardship/upgrade, no ask'}
                 else {'Email'}
        $email.Add((Tag $p ($(if ($isDnc) {$DNC} else {'OK'})) $route))
    }
}

$rank = { param($rows) $rows | Sort-Object @{e={$_.contact_status -eq 'OK'};Descending=$true}, @{e={$_.timing_flag -ne ''};Descending=$true}, @{e='propensity_score';Descending=$true}, @{e='lifetime_since_2024';Descending=$true} }
& $rank $call  | Export-Csv (Join-Path $outDir 'call_list.csv')  -NoTypeInformation
& $rank $email | Export-Csv (Join-Path $outDir 'email_list.csv') -NoTypeInformation
& $rank $major | Export-Csv (Join-Path $outDir 'major_gifts_handoff.csv') -NoTypeInformation
$excluded | Sort-Object reason, constituent_id | Export-Csv (Join-Path $outDir 'excluded.csv') -NoTypeInformation
$dncAll = @($call + $email + $major | Where-Object contact_status -ne 'OK')
$dncAll | Select-Object constituent_id, contact_status, constituent_type, lifetime_since_2024, last_gift_date, monthly_status, assigned_to |
    Sort-Object lifetime_since_2024 -Descending | Export-Csv (Join-Path $outDir 'do_not_contact.csv') -NoTypeInformation
$profiles | ForEach-Object { Tag $_ ($(if ($_.do_not_solicit -eq 'yes') {$DNC} else {'OK'})) '' } | Select-Object * -ExcludeProperty route |
    Sort-Object lifetime_since_2024 -Descending | Export-Csv (Join-Path $outDir 'donor_profiles.csv') -NoTypeInformation

# ---------- Summary ----------
$fmt = { param($v) '$' + ('{0:N0}' -f $v) }
$emailBands = $email | Group-Object propensity_band | ForEach-Object { "$($_.Name): $($_.Count)" }
$top = & $rank $call | Select-Object -First 15
$okCount  = { param($l) @($l | Where-Object contact_status -eq 'OK').Count }
$dncCount = { param($l) @($l | Where-Object contact_status -ne 'OK').Count }
$md = @"
# MCFB donor outreach - week of $($monday.ToString('yyyy-MM-dd'))

Current fiscal year: FY$($curFY-2000) (Jul-Jun). IDs and totals only.

| Queue | OK to contact | DO NOT CONTACT | Lifetime giving since 2024 |
|---|---:|---:|---:|
| Call (10K-50K) | $(& $okCount $call) | $(& $dncCount $call) | $(& $fmt (($call | Measure-Object lifetime_since_2024 -Sum).Sum)) |
| Email (<10K) | $(& $okCount $email) | $(& $dncCount $email) | $(& $fmt (($email | Measure-Object lifetime_since_2024 -Sum).Sum)) |
| Major gift handoff (>50K) | $(& $okCount $major) | $(& $dncCount $major) | $(& $fmt (($major | Measure-Object lifetime_since_2024 -Sum).Sum)) |
| Held back (timing) | $($excluded.Count) | | see excluded.csv |

Held back by reason: $(($excluded | Group-Object reason | ForEach-Object { "$($_.Name) $($_.Count)" }) -join '; ')

Email list propensity: $($emailBands -join ', ')

## Call list
| ID | Status | Type | Lifetime | FY$($curFY-2001) | FY$($curFY-2000) YTD | Last gift | Score | Timing | Route | Owner |
|---|---|---|---:|---:|---:|---|---:|---|---|---|
$(($top | ForEach-Object { $r=$_; "| $($r.constituent_id) | $($r.contact_status) | $($r.constituent_type) | $(& $fmt $r.lifetime_since_2024) | $(& $fmt $r.("fy{0}_total" -f ($curFY-2001))) | $(& $fmt $r.("fy{0}_to_date" -f ($curFY-2000))) | $($r.last_gift_date) | $($r.propensity_score) | $($r.timing_flag) | $($r.route) | $($r.assigned_to) |" }) -join "`n")

## Partner network this week
$($partnerRows.Count) partner agencies; $(($partnerRows | Measure-Object scheduled_dists_this_week -Sum).Sum) distributions scheduled this week, $(($partnerRows | Measure-Object expected_hh_this_week -Sum).Sum) expected households (aggregate). Calendar cancellations: $(($partnerRows | Measure-Object cancelled_calendar -Sum).Sum).

$(if ($synReport.Count) { "## SYNTHETIC talking points (made-up practice data)`n" + (($synReport | ForEach-Object { "- $($_.fiscal_year): $('{0:N0}' -f [double]$_.pounds_distributed) lb distributed, $('{0:N0}' -f [double]$_.meals_equivalent) meals, `$$($_.cost_per_meal)/meal, $([math]::Round([double]$_.pct_spent_on_programs*100,1))% to programs" }) -join "`n") + "`n- Lowest stock (weeks of supply): " + (($synInventory | Sort-Object { [double]$_.weeks_of_supply } | Select-Object -First 3 | ForEach-Object { "$($_.category) $($_.weeks_of_supply)" }) -join ', ') + "`n- Partner orders, last 12 weeks: $('{0:N0}' -f (($partnerRows | Measure-Object synth_lbs_12wk -Sum).Sum)) lb across $(($partnerRows | Measure-Object synth_orders_12wk -Sum).Sum) orders" })

Propensity is built from giving recency, frequency, multi-year loyalty, monthly status, year-over-year trend, positive contact outcomes, events, volunteer hours, and SYNTHETIC giving capacity (income-based headroom).
"@
$md | Out-File (Join-Path $outDir 'summary.md') -Encoding utf8
Write-Output "Wrote $outDir"
Write-Output $md
