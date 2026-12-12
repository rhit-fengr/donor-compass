<#
  Adds the "Outreach" tab to the Docket.
  Patches BOTH template.html (so build_docket.py keeps the tabs on rebuild) and docket.html.
  Safe to re-run: removes any earlier copy of the tabs first. Keeps a one-time .pre-outreach.bak.

  Usage: powershell -ExecutionPolicy Bypass -File Install-DocketTabs.ps1 -DocketDir .. [-Uninstall]
#>
param([Parameter(Mandatory)][string]$DocketDir, [switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false)
$sections = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'docket_tabs\outreach_sections.html'), $utf8)
$script   = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'docket_tabs\outreach_script.html'), $utf8)

$NAV_OLD   = '<a href="#weekly" data-t="weekly">Weekly report</a></nav>'
$NAV_NEW   = '<a href="#weekly" data-t="weekly">Weekly report</a><a href="#outreach" data-t="outreach">Outreach</a></nav>'
$TABS_OLD  = '["today", "dashboard", "weekly"]'
$TABS_NEW  = '["today", "dashboard", "weekly", "outreach"]'
$CALL_OLD  = '({today, dashboard, weekly})[t]();'
$CALL_NEW  = '({today, dashboard, weekly, outreach: () => window.OX.outreach()})[t]();'
# earlier install that also had a "Partners & supply" tab (dropped 2026-12-12); stripped on re-run
$NAV_V1    = '<a href="#weekly" data-t="weekly">Weekly report</a><a href="#outreach" data-t="outreach">Outreach</a><a href="#network" data-t="network">Partners &amp; supply</a></nav>'
$TABS_V1   = '["today", "dashboard", "weekly", "outreach", "network"]'
$CALL_V1   = '({today, dashboard, weekly, outreach: () => window.OX.outreach(), network: () => window.OX.network()})[t]();'
$FOOT      = '<p class="under" id="foot">'

foreach ($name in 'template.html', 'docket.html') {
    $f = Join-Path $DocketDir $name
    if (-not (Test-Path $f)) { Write-Warning "skip $name (not found)"; continue }
    $t = [IO.File]::ReadAllText($f, $utf8)
    $bak = "$f.pre-outreach.bak"
    if (-not (Test-Path $bak)) { [IO.File]::WriteAllText($bak, $t, $utf8) }

    # Integrated weekly plan owns navigation. Refresh only the candidate-pool fragments.
    if ($t.Contains('id="v-outreach-plan"')) {
        if ($Uninstall) { throw "Integrated weekly plan depends on the candidate-pool fragments; uninstall is not supported." }
        $t = [regex]::Replace($t, '(?s)<!-- OUTREACH-SECTIONS:BEGIN.*?<!-- OUTREACH-SECTIONS:END -->', [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $sections.TrimEnd() })
        $t = [regex]::Replace($t, '(?s)<!-- OUTREACH-SCRIPT:BEGIN.*?<!-- OUTREACH-SCRIPT:END -->', [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $script.TrimEnd() })
        [IO.File]::WriteAllText($f, $t, $utf8)
        "Refreshed candidate pool in $name"
        continue
    }

    # 1. remove any earlier install
    $t = [regex]::Replace($t, '(?s)<!-- OUTREACH-SECTIONS:BEGIN.*?<!-- OUTREACH-SECTIONS:END -->\r?\n?', '')
    $t = [regex]::Replace($t, '(?s)<!-- OUTREACH-SCRIPT:BEGIN.*?<!-- OUTREACH-SCRIPT:END -->\r?\n?', '')
    $t = $t.Replace($NAV_V1, $NAV_OLD).Replace($TABS_V1, $TABS_OLD).Replace($CALL_V1, $CALL_OLD)
    $t = $t.Replace($NAV_NEW, $NAV_OLD).Replace($TABS_NEW, $TABS_OLD).Replace($CALL_NEW, $CALL_OLD)

    if (-not $Uninstall) {
        foreach ($need in $NAV_OLD, $TABS_OLD, $CALL_OLD, $FOOT, 'const DATA =') {
            if (-not $t.Contains($need)) { throw "$name changed shape: can't find '$need'. Not patching." }
        }
        $t = $t.Replace($NAV_OLD, $NAV_NEW).Replace($TABS_OLD, $TABS_NEW).Replace($CALL_OLD, $CALL_NEW)
        $i = $t.IndexOf($FOOT); $t = $t.Insert($i, $sections)
        $j = $t.LastIndexOf('<script>', $t.IndexOf('const DATA ='))
        $t = $t.Insert($j, $script)
    }
    [IO.File]::WriteAllText($f, $t, $utf8)
    "{0} {1}" -f ($(if ($Uninstall) {'Removed tabs from'} else {'Installed tabs in'})), $name
}
