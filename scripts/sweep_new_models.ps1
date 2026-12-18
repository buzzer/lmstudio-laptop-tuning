param([ValidateSet('qwen36','gemma26')][string]$Which, [int]$Ctx = 32768, [int]$Pbs = 512, [double]$Offload = 1, [int]$KvGpu = 1, [string]$Label = '', [int]$Long = 0)
# Writes a load config for the model, loads it and measures a short (or long) prompt.
$models = @{
  qwen36  = @('qwen3.6-35b-a3b', 'unsloth\Qwen3.6-35B-A3B-GGUF\Qwen3.6-35B-A3B-UD-Q3_K_M.gguf.json')
  gemma26 = @('gemma-4-26b-a4b-it', 'unsloth\gemma-4-26B-A4B-it-GGUF\gemma-4-26B-A4B-it-UD-Q4_K_M.gguf.json')
}
$model = $models[$Which][0]
$f = "$env:USERPROFILE\.lmstudio\.internal\user-concrete-model-default-config\$($models[$Which][1])"
New-Item -ItemType Directory -Force (Split-Path $f) | Out-Null
$load = [ordered]@{
  'llm.load.contextLength' = $Ctx; 'llm.load.llama.acceleration.offloadRatio' = $Offload; 'llm.load.llama.cpuThreadPoolSize' = 8
  'llm.load.llama.evalBatchSize' = $Pbs; 'llm.load.llama.physicalBatchSize' = $Pbs; 'llm.load.numParallelSessions' = 1
  'llm.load.llama.keepModelInMemory' = $false; 'llm.load.llama.tryMmap' = $false; 'llm.load.llama.flashAttention' = $true
  'llm.load.offloadKVCacheToGpu' = [bool]$KvGpu
  'llm.load.llama.kCacheQuantizationType' = @{ checked = $true; value = 'q8_0' }; 'llm.load.llama.vCacheQuantizationType' = @{ checked = $true; value = 'q8_0' }
}
$tag = "$Which ctx=$Ctx pbs=$Pbs off=$Offload kvgpu=$KvGpu $Label"
lms unload --all *> $null
@{ preset = ''; operation = @{ fields = @() }; load = @{ fields = @($load.Keys | ForEach-Object { @{ key = $_; value = $load[$_] } }) } } | ConvertTo-Json -Depth 10 | Set-Content $f -Encoding utf8NoBOM
Start-Sleep 3
$o = lms load $model -y 2>&1 | Out-String
if ($LASTEXITCODE -ne 0) { "$tag -> LOAD FAILED: $("$($o -split "`n" | Where-Object { $_ -match 'Failed|allocate|rror' } | Select-Object -Last 1)".Trim())"; return }
try {
  function Ask($text, $max) {
    $b = @{ model = $model; temperature = 0; max_tokens = $max; messages = @(@{ role = 'user'; content = $text }) } | ConvertTo-Json -Depth 5
    Invoke-RestMethod http://127.0.0.1:1234/api/v0/chat/completions -Method Post -ContentType 'application/json' -Body $b -TimeoutSec 550 -ErrorAction Stop
  }
  Ask 'Hi' 5 | Out-Null
  if ($Long) {
    $text = (1..$Long | ForEach-Object { "Item $_ : the build step compiles module number $_ and reports status." }) -join "`n"
    $res = @(Ask "[run $(Get-Random)] Read the log and then explain briefly what a build system does.`n$text" 300)
  } else {
    $filler = (1..60 | ForEach-Object { "Line $_ : The quick brown fox jumps over the lazy dog while the compiler optimizes loops." }) -join "`n"
    $res = @(1..2 | ForEach-Object { Ask "[run $(Get-Random)] Summarize the following text in two sentences, then count from 1 to 40 in words.`n$filler" 200 })
  }
  $ttft = ($res | ForEach-Object { $_.stats.time_to_first_token } | Measure-Object -Average).Average
  $gen = ($res | ForEach-Object { $_.stats.tokens_per_second } | Measure-Object -Average).Average
  $free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
  "$tag -> OK: prefill=$([int]($res[-1].usage.prompt_tokens / $ttft)) gen=$([math]::Round($gen,1)) ttft=$([math]::Round($ttft,1))s free=$([math]::Round($free,1))"
} catch { "$tag -> INFERENCE FAILED: $($_.ErrorDetails.Message -replace '\s+', ' ')" }
lms unload --all *> $null
