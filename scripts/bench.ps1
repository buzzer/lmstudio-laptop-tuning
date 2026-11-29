param([string]$Model, [string]$Label = "baseline", [string[]]$LoadArgs = @())
$ErrorActionPreference = 'Stop'
function Get-Mem {
  $os = Get-CimInstance Win32_OperatingSystem
  $g = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage','\GPU Adapter Memory(*)\Shared Usage' -ErrorAction SilentlyContinue).CounterSamples
  $ded = ($g | ? Path -match 'dedicated' | Measure-Object CookedValue -Sum).Sum
  $sh  = ($g | ? Path -match 'shared' | Measure-Object CookedValue -Sum).Sum
  [pscustomobject]@{ FreeGB = $os.FreePhysicalMemory/1MB; DedGB = $ded/1GB; ShGB = $sh/1GB }
}
lms unload --all 2>&1 | Out-Null
Start-Sleep 3
$m0 = Get-Mem
$sw = [Diagnostics.Stopwatch]::StartNew()
$out = & lms load $Model -y @LoadArgs 2>&1
$loadS = $sw.Elapsed.TotalSeconds
if ($LASTEXITCODE -ne 0) { "LOAD FAILED: $out"; exit 1 }
Start-Sleep 2
$m1 = Get-Mem
$filler = (1..60 | % { "Line $_ : The quick brown fox jumps over the lazy dog while the compiler optimizes loops." }) -join "`n"
$body = @{ model = $Model; temperature = 0; max_tokens = 200; stream = $false
  messages = @(@{ role = 'user'; content = "Summarize the following text in two sentences, then count from 1 to 40 in words.`n$filler" }) } | ConvertTo-Json -Depth 5
$warm = @{ model = $Model; max_tokens = 5; messages = @(@{ role = 'user'; content = 'Hi' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:1234/api/v0/chat/completions -Method Post -ContentType 'application/json' -Body $warm -TimeoutSec 600 | Out-Null
$res = @()
foreach ($i in 1..2) {
  $b2 = $body.Replace('Summarize', "[run $(Get-Random)] Summarize")
  $res += Invoke-RestMethod http://127.0.0.1:1234/api/v0/chat/completions -Method Post -ContentType 'application/json' -Body $b2 -TimeoutSec 600
}
$r = $res[-1]
$m2 = Get-Mem
[pscustomobject]@{
  Model = $Model; Label = $Label; LoadS = [math]::Round($loadS,1)
  PromptTok = $r.usage.prompt_tokens; GenTok = $r.usage.completion_tokens
  TTFT_s = [math]::Round(($res | % { $_.stats.time_to_first_token } | Measure-Object -Average).Average,2)
  PrefillTokS = [math]::Round($r.usage.prompt_tokens / (($res | % { $_.stats.time_to_first_token } | Measure-Object -Average).Average),0)
  GenTokS = [math]::Round(($res | % { $_.stats.tokens_per_second } | Measure-Object -Average).Average,1)
  RAMusedGB = [math]::Round($m0.FreeGB - $m2.FreeGB,2)
  VRAMdedGB = [math]::Round($m2.DedGB - $m0.DedGB,2)
  GPUsharedGB = [math]::Round($m2.ShGB - $m0.ShGB,2)
  FreeAfterGB = [math]::Round($m2.FreeGB,2)
  Runtime = $r.runtime
} | ConvertTo-Json -Compress

