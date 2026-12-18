<#
.SYNOPSIS
Collects answers to the coding tasks. Score them afterwards with check_coding.py.
.EXAMPLE
pwsh -File run_coding.ps1 -Models openai/gpt-oss-20b,qwen3-coder-30b-a3b-instruct -Out results\2027-01-01
#>
param(
  [Parameter(Mandatory)][string[]]$Models,
  [string]$Out = "$PSScriptRoot\results\$(Get-Date -Format yyyy-MM-dd)",
  [double[]]$Temperatures = @(0, 0.7, 0.7),
  [int]$MaxTokens = 6000,
  [ValidateSet('', 'none', 'low', 'medium', 'high')][string]$ReasoningEffort = ''   # '' = model default; 'none' switches thinking off (Qwen3.6, Gemma 4)
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Models = @($Models -split ',')
$tasks = Get-Content "$PSScriptRoot\tasks.json" -Raw -Encoding utf8 | ConvertFrom-Json
New-Item -ItemType Directory -Force $Out | Out-Null
if ((lms ps 2>&1 | Out-String) -match 'GENERATING') { throw 'abort: a model is generating right now' }

$robotYaml = @'
# mobile base
controller:
  max_linear_speed: 0.8   # m/s
  max_angular_speed: 1.2  # rad/s
  max_linear_accel: 0.5
safety:
  min_obstacle_distance: 0.25
  max_linear_speed_docking: 0.1
'@ -replace "`r", ''

$tools = @(
  @{ type = 'function'; function = @{ name = 'read_file'; description = 'Read a text file'
      parameters = @{ type = 'object'; properties = @{ path = @{ type = 'string' } }; required = @('path') } } }
  @{ type = 'function'; function = @{ name = 'write_file'; description = 'Overwrite a text file with new content'
      parameters = @{ type = 'object'; properties = @{ path = @{ type = 'string' }; content = @{ type = 'string' } }; required = @('path', 'content') } } }
)

function Invoke-Chat($body) {
  Invoke-RestMethod http://127.0.0.1:1234/v1/chat/completions -Method Post -ContentType 'application/json; charset=utf-8' -Body ($body | ConvertTo-Json -Depth 12) -TimeoutSec 900
}

foreach ($model in $Models) {
  $ErrorActionPreference = 'Continue'
  lms unload --all *> $null
  lms load $model -y *> $null
  if ($LASTEXITCODE -ne 0) { throw "load failed: $model" }
  $ErrorActionPreference = 'Stop'
  $results = [System.Collections.ArrayList]@()
  $file = "$Out\coding_$($model -replace '[\\/@:]', '_').json"
  foreach ($task in $tasks) {
    for ($run = 0; $run -lt $Temperatures.Count; $run++) {
      $messages = [System.Collections.ArrayList]@(@{ role = 'user'; content = $task.prompt })
      $calls = [System.Collections.ArrayList]@()
      $tokens = 0; $finish = ''; $content = ''
      $sw = [Diagnostics.Stopwatch]::StartNew()
      try {
        foreach ($turn in 1..6) {
          $body = @{ model = $model; temperature = $Temperatures[$run]; top_p = 0.8; top_k = 20; max_tokens = $MaxTokens; messages = $messages }
          if ($task.tool_task) { $body.tools = $tools }
          if ($ReasoningEffort) { $body.reasoning_effort = $ReasoningEffort }
          $r = Invoke-Chat $body
          $msg = $r.choices[0].message
          $finish = $r.choices[0].finish_reason
          $tokens += $r.usage.completion_tokens
          $content = "$($msg.content)"
          if (-not $msg.tool_calls) { break }
          [void]$messages.Add(@{ role = 'assistant'; content = $content; tool_calls = @($msg.tool_calls) })
          foreach ($call in $msg.tool_calls) {
            try { $a = $call.function.arguments | ConvertFrom-Json } catch { $a = $null }
            [void]$calls.Add(@{ name = $call.function.name; path = "$($a.path)"; content = "$($a.content)" })
            $reply = if ($call.function.name -eq 'read_file' -and "$($a.path)" -match 'robot\.yaml$') { $robotYaml }
                     elseif ($call.function.name -eq 'write_file') { 'ok' }
                     else { 'error: no such file or tool' }
            [void]$messages.Add(@{ role = 'tool'; tool_call_id = $call.id; content = $reply })
          }
        }
      } catch { $finish = "error: $($_.Exception.Message)" }
      [void]$results.Add([ordered]@{ id = $task.id; run = $run + 1; temperature = $Temperatures[$run]; finish = $finish
          seconds = [math]::Round($sw.Elapsed.TotalSeconds, 1); completion_tokens = $tokens; content = $content; tool_calls = @($calls) })
      ConvertTo-Json -InputObject @($results) -Depth 8 | Set-Content $file -Encoding utf8NoBOM
      "$model $($task.id) run $($run + 1): $finish, $([int]$sw.Elapsed.TotalSeconds)s"
    }
  }
}
lms unload --all *> $null
