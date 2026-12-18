param([Parameter(Mandatory)][string[]]$Models)
# Short-prompt speed test with each model's saved load settings (~1,300 prompt tokens, 200 output, mean of 2).
$ErrorActionPreference = 'Stop'
$Models = @($Models -split ',')
"AC power: $((Get-CimInstance -Namespace root\wmi -ClassName BatteryStatus).PowerOnline)"
$filler = (1..60 | ForEach-Object { "Line $_ : The quick brown fox jumps over the lazy dog while the compiler optimizes loops." }) -join "`n"
foreach ($model in $Models) {
  $ErrorActionPreference = 'Continue'
  lms unload --all *> $null
  lms load $model -y *> $null
  if ($LASTEXITCODE -ne 0) { "$model : load failed"; continue }
  $ErrorActionPreference = 'Stop'
  $ask = { param($text, $max) Invoke-RestMethod http://127.0.0.1:1234/api/v0/chat/completions -Method Post -ContentType 'application/json' -Body (@{ model = $model; temperature = 0; max_tokens = $max; messages = @(@{ role = 'user'; content = $text }) } | ConvertTo-Json -Depth 5) -TimeoutSec 600 }
  & $ask 'Hi' 5 | Out-Null
  $res = @(1..2 | ForEach-Object { & $ask "[run $(Get-Random)] Summarize the following text in two sentences, then count from 1 to 40 in words.`n$filler" 200 })
  $ttft = ($res | ForEach-Object { $_.stats.time_to_first_token } | Measure-Object -Average).Average
  $gen = ($res | ForEach-Object { $_.stats.tokens_per_second } | Measure-Object -Average).Average
  "{0} : prefill {1} tok/s, generation {2} tok/s, context {3}" -f $model, [int]($res[-1].usage.prompt_tokens / $ttft), [math]::Round($gen, 1), $res[-1].model_info.context_length
}
lms unload --all *> $null
