param(
  [string]$Base = "http://127.0.0.1:8000",
  [switch]$Quiet
)

function say($t){ if(-not $Quiet){ Write-Host $t -ForegroundColor Cyan } }

# --- 0) Wait for server --------------------------------------------------------
$deadline = (Get-Date).AddSeconds(45)
$health = "down"
while((Get-Date) -lt $deadline){
  try{
    $resp = Invoke-WebRequest -UseBasicParsing "$Base/healthz" -TimeoutSec 5
    $health = ($resp.Content | Out-String).Trim()
    break
  } catch {
    Start-Sleep -Milliseconds 800
  }
}
say "health: $health"
if ($health -notmatch 'ok' -and $health -notmatch 'true') {
  throw "API not healthy at $Base. Is the dev server running?"
}

# --- 1) Seed/scan jobs ---------------------------------------------------------
Invoke-WebRequest -UseBasicParsing -Method POST "$Base/ingest" | Out-Null

# --- 2) Pick a job id ----------------------------------------------------------
$root  = Invoke-WebRequest "$Base/"
$jobId = ($root.Links | Where-Object { $_.href -match '^/jobs/.+/tailor$' } | Select-Object -First 1).href `
         -replace '^/jobs/','' -replace '/tailor$',''
if (-not $jobId) { $jobId = ([regex]::Match($root.Content,'/jobs/([a-f0-9]{32})/tailor')).Groups[1].Value }
if (-not $jobId) { throw "Could not find a job id on /" }
say "job: $jobId"

# --- 3) Prepare (cover letter + app row) --------------------------------------
$packet = Invoke-WebRequest -UseBasicParsing -Method POST "$Base/jobs/$jobId/tailor"
$appId = ([regex]::Match($packet.Content,'cl_text_([a-f0-9]{32})')).Groups[1].Value
if (-not $appId) { throw "Could not extract application id from tailor response" }
say "app: $appId"

# --- 4) Save one Q&A -----------------------------------------------------------
$qaBody = @{ question="Why you?"; answer="Strong SQL + Python; experimentation; comms." } | ConvertTo-Json
Invoke-WebRequest -UseBasicParsing -Uri "$Base/applications/$appId/qa" -Method POST -Body $qaBody -ContentType "application/json" | Out-Null
say "qa: saved"

# --- 5) Propose to first mission ----------------------------------------------
try{
  $missions = Invoke-WebRequest "$Base/missions"
  $mid = ([regex]::Matches($missions.Content,'/missions/([a-f0-9]{32})/propose_form') | Select-Object -First 1).Groups[1].Value
  if ($mid) {
    Invoke-WebRequest -UseBasicParsing -Method POST -Uri "$Base/missions/$mid/propose" -Body @{ rate=42; note="smoke" } | Out-Null
    say "mission: proposed"
  } else {
    say "mission: none"
  }
} catch { say "mission: skip ($($_.Exception.Message))" }

# --- 6) Admin has rows ---------------------------------------------------------
try{
  $html = Invoke-WebRequest "$Base/missions/admin/list?token=devsecret" | Select -Expand Content
  $saw  = $html -match 'hx-post="/missions/proposals/.+/status"'
  say ("admin rows: {0}" -f ($(if($saw){'ok'}else{'missing'})))
} catch {
  say "admin rows: error ($($_.Exception.Message))"
}
