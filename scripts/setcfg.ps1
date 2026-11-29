param([string]$File, [hashtable]$Set)
$j = Get-Content $File -Raw | ConvertFrom-Json
$fields = [System.Collections.ArrayList]@($j.load.fields)
foreach ($k in $Set.Keys) {
  $f = $fields | ? key -eq $k
  if ($f) { $f.value = $Set[$k] } else { [void]$fields.Add([pscustomobject]@{ key = $k; value = $Set[$k] }) }
}
$j.load.fields = $fields.ToArray()
$j | ConvertTo-Json -Depth 10 | Set-Content $File -Encoding utf8NoBOM
