param([string]$Label, [hashtable]$Set = @{}, [string[]]$Remove = @(), [switch]$AsIs, [int]$Long = 0)
# Misst die ByteShape-IQ4_XS-Datei von Qwen3-30B-A3B-Instruct-2507; Basis ist scripts/byteshape-iq4-base-config.json.
$model = 'qwen3-30b-a3b-instruct-2507@iq4_xs'
$f = "$env:USERPROFILE\.lmstudio\.internal\user-concrete-model-default-config\byteshape\Qwen3-30B-A3B-Instruct-2507-IQ4\Qwen3-30B-A3B-Instruct-2507-IQ4_XS-3.87bpw.gguf.json"
$baseFile = "$PSScriptRoot\byteshape-iq4-base-config.json"
lms unload --all *> $null
if (-not $AsIs) {
  $j = Get-Content $baseFile -Raw | ConvertFrom-Json
  $fields = [System.Collections.ArrayList]@($j.load.fields | Where-Object { $Remove -notcontains $_.key })
  foreach ($k in $Set.Keys) {
    $e = $fields | Where-Object key -eq $k
    if ($e) { $e.value = $Set[$k] } else { [void]$fields.Add([pscustomobject]@{ key = $k; value = $Set[$k] }) }
  }
  $j.load.fields = $fields.ToArray()
  $j | ConvertTo-Json -Depth 10 | Set-Content $f -Encoding utf8NoBOM
}
Start-Sleep 3
$free0 = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
$sw = [Diagnostics.Stopwatch]::StartNew()
$o = lms load $model -y 2>&1 | Out-String
if ($LASTEXITCODE -ne 0) {
  $c = "$($o -split "`n" | Where-Object { $_ -match 'Failed|allocate|not found' } | Select-Object -Last 1)".Trim()
  "$Label -> LOAD FAILED: $c"; return
}
$load = [math]::Round($sw.Elapsed.TotalSeconds, 1)
$cfg = ((Invoke-RestMethod http://127.0.0.1:1234/api/v1/models).models | Where-Object key -eq $model).loaded_instances.config
try {
  function Ask($text, $max) {
    $b = @{ model = $model; temperature = 0; max_tokens = $max; messages = @(@{ role = 'user'; content = $text }) } | ConvertTo-Json -Depth 5
    Invoke-RestMethod http://127.0.0.1:1234/api/v0/chat/completions -Method Post -ContentType 'application/json' -Body $b -TimeoutSec 550 -ErrorAction Stop
  }
  Ask 'Hi' 5 | Out-Null
  if ($Long) {
    $text = (1..$Long | ForEach-Object { "Item $_ : the build step compiles module number $_ and reports status." }) -join "`n"
    $res = @(Ask "[run $(Get-Random)] Read the log and then explain in detail what a build system does.`n$text" 400)
  } else {
    $filler = (1..60 | ForEach-Object { "Line $_ : The quick brown fox jumps over the lazy dog while the compiler optimizes loops." }) -join "`n"
    $res = @(1..2 | ForEach-Object { Ask "[run $(Get-Random)] Summarize the following text in two sentences, then count from 1 to 40 in words.`n$filler" 200 })
  }
  $ttft = ($res | ForEach-Object { $_.stats.time_to_first_token } | Measure-Object -Average).Average
  $gen = ($res | ForEach-Object { $_.stats.tokens_per_second } | Measure-Object -Average).Average
  $free1 = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
  "{0} -> OK: load={1}s prompt={2}tok ttft={3}s prefill={4} gen={5} ramUsed={6:N1} free={7:N1} | ctx={8} ebs={9} pbs={10} fa={11} kvGpu={12}" -f $Label, $load, $res[-1].usage.prompt_tokens, [math]::Round($ttft,1), [int]($res[-1].usage.prompt_tokens/$ttft), [math]::Round($gen,1), ($free0-$free1), $free1, $cfg.context_length, $cfg.eval_batch_size, $cfg.physical_batch_size, $cfg.flash_attention, $cfg.offload_kv_cache_to_gpu
} catch {
  "$Label -> INFERENCE FAILED: $($_.ErrorDetails.Message)"
}

