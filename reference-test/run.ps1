<#
.SYNOPSIS
Reference quality test for local LM Studio models.
.EXAMPLE
pwsh -File run.ps1 -Models qwen3-coder-30b-a3b-instruct -Out results\2027-01-01
.EXAMPLE
pwsh -File run.ps1 -Models model-a,model-b -Blind   # hides which answers belong to which model
#>
param(
  [Parameter(Mandatory)][string[]]$Models,
  [string]$Out = "$PSScriptRoot\results\$(Get-Date -Format yyyy-MM-dd)",
  [switch]$Blind,
  [int]$MaxTokens = 1500,
  [ValidateSet('', 'none', 'low', 'medium', 'high')][string]$ReasoningEffort = ''   # '' = model default; 'none' = thinking off
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Models = @($Models -split ',')
$tasks = Get-Content "$PSScriptRoot\tasks.json" -Raw -Encoding utf8 | ConvertFrom-Json
New-Item -ItemType Directory -Force $Out | Out-Null

if ((lms ps 2>&1 | Out-String) -match 'GENERATING') { throw 'abort: a model is generating right now' }
if ($Blind) { $Models = @($Models | Sort-Object { Get-Random }) }

$map = [ordered]@{}
for ($i = 0; $i -lt $Models.Count; $i++) {
  $model = $Models[$i]
  $label = if ($Blind) { [string][char](65 + $i) } else { $model -replace '[\\/@:]', '_' }
  $map[$label] = $model
  $ErrorActionPreference = 'Continue'
  lms unload --all *> $null
  lms load $model -y *> $null
  if ($LASTEXITCODE -ne 0) { throw "load failed: $label" }
  $ErrorActionPreference = 'Stop'
  $md = foreach ($temp in 0, 0.7) {
    foreach ($task in $tasks) {
      $body = @{ model = $model; temperature = $temp; top_p = 0.8; top_k = 20; max_tokens = $MaxTokens
                 messages = @(@{ role = 'user'; content = $task.prompt }) }
      if ($ReasoningEffort) { $body.reasoning_effort = $ReasoningEffort }
      $body = $body | ConvertTo-Json -Depth 5
      $r = Invoke-RestMethod http://127.0.0.1:1234/v1/chat/completions -Method Post -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 600
      "### $($task.id) (Temperatur $temp) [$($r.choices[0].finish_reason)]`n`n$($r.choices[0].message.content)`n"
    }
  }
  $md | Set-Content "$Out\answers_$label.md" -Encoding utf8NoBOM
  "done: $label"
}
lms unload --all *> $null
if ($Blind) { $map | ConvertTo-Json | Set-Content "$Out\mapping.json" -Encoding utf8NoBOM }
