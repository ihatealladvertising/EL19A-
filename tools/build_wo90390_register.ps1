$repo = Split-Path -Parent $PSScriptRoot
[xml]$xml = Get-Content (Join-Path $repo 'CALIBRATIONS\EL19A_8CMCKRN5_curated_v23.xml')
$known = @{
  '0x0FEE0'='END_TO_END_TARGET_PATH'; '0x094EE'='END_TO_END_TARGET_PATH'; '0x097F4'='END_TO_END_TARGET_PATH';
  '0x0A552'='END_TO_END_TARGET_PATH'; '0x0AB22'='END_TO_END_TARGET_PATH'; '0x0F050'='END_TO_END_TARGET_PATH';
  '0x0F062'='END_TO_END_TARGET_PATH'; '0x0E904'='END_TO_END_TARGET_PATH'; '0x0E914'='END_TO_END_TARGET_PATH';
  '0x0C2D6'='TARGET_READER_AND_PARTIAL_PATH'; '0x10D7A'='TARGET_READER_AND_PARTIAL_PATH'; '0x0EE96'='TARGET_READER_AND_PARTIAL_PATH';
  '0x0F2A6'='TARGET_READER_AND_PARTIAL_PATH'; '0x0F39E'='TARGET_READER_AND_PARTIAL_PATH'; '0x0E9FC'='END_TO_END_TARGET_PATH';
  '0x10AF4'='TARGET_READER_AND_PARTIAL_PATH'; '0x10B14'='TARGET_READER_AND_PARTIAL_PATH';
  '0x100BE'='END_TO_END_TARGET_PATH'; '0x12A0E'='END_TO_END_TARGET_PATH';
  '0x0C0D6'='END_TO_END_TARGET_PATH'; '0x10266'='END_TO_END_TARGET_PATH'; '0x10D42'='END_TO_END_TARGET_PATH';
  '0x1100A'='TARGET_READER_AND_PARTIAL_PATH'; '0x10EEA'='TARGET_READER_AND_PARTIAL_PATH';
  '0x1104A'='TARGET_READER_AND_PARTIAL_PATH'; '0x10F2A'='TARGET_READER_AND_PARTIAL_PATH';
  '0x12CBE'='TARGET_READER_AND_PARTIAL_PATH'; '0x12BDE'='TARGET_READER_AND_PARTIAL_PATH';
  '0x12C7E'='TARGET_READER_AND_PARTIAL_PATH'; '0x12B9E'='TARGET_READER_AND_PARTIAL_PATH';
  '0x10F8A'='TARGET_READER_AND_PARTIAL_PATH'; '0x12D58'='TARGET_READER_AND_PARTIAL_PATH';
  '0x09796'='END_TO_END_TARGET_PATH'; '0x09106'='TARGET_READER_AND_PARTIAL_PATH';
  '0x11FC4'='END_TO_END_TARGET_PATH'; '0x09746'='END_TO_END_TARGET_PATH'; '0x0EDF0'='END_TO_END_TARGET_PATH';
  '0x09B2E'='END_TO_END_TARGET_PATH'; '0x09C2E'='END_TO_END_TARGET_PATH'; '0x09DAE'='END_TO_END_TARGET_PATH';
  '0x0A0F2'='TARGET_READER_AND_PARTIAL_PATH'; '0x0E850'='TARGET_READER_AND_PARTIAL_PATH';
  '0x0B012'='TARGET_READER_AND_PARTIAL_PATH'; '0x09B1E'='TARGET_READER_AND_PARTIAL_PATH'; '0x0EA90'='TARGET_READER_AND_PARTIAL_PATH'
}
$rows = [System.Collections.Generic.List[string]]::new()
$rows.Add("address`tname_or_role`ttype`tscaling`tdimensions`tstorageaddress`tstorage_type`tcoverage_state`tevidence_status`tnext_discriminator")
foreach ($node in $xml.SelectNodes('//table')) {
  $addr = [string]$node.storageaddress
  if ([string]::IsNullOrWhiteSpace($addr)) { continue }
  $name = ([string]$node.name) -replace "`t|`r|`n", ' '
  $name = $name -replace '\s+', ' '
  $type = [string]$node.type
  $scale = [string]$node.scaling
  $sx = [string]$node.sizex; $sy = [string]$node.sizey
  $dims = if ($sx -and $sy) { "${sx}x${sy}" } elseif ($sy) { "1x${sy}" } elseif ($sx) { "${sx}x1" } else { 'unspecified' }
  $state = if ($known.ContainsKey($addr.ToUpper())) { $known[$addr.ToUpper()] } else { 'TARGET_STRUCTURE_ONLY' }
  $evidence = if ($state -eq 'TARGET_STRUCTURE_ONLY') { 'structural XML inventory; no integrated runtime edge in this pass' } else { 'see EL19A_CALIBRATION_TO_RUNTIME_EDGE_LEDGER_V1.tsv' }
  $next = if ($state -eq 'TARGET_STRUCTURE_ONLY') { 'locate target reader/query and classify downstream consumer' } else { 'refine equation, branch ordering, or physical endpoint where marked open' }
  $rows.Add("$addr`t$name`t$type`t$scale`t$dims`t$addr`t$([string]$node.storagetype)`t$state`t$evidence`t$next")
}
$rows | Set-Content (Join-Path $repo 'EVIDENCE\EL19A_END_TO_END_CALIBRATION_TABLE_REGISTER_V1.tsv') -Encoding UTF8
$rows.Count - 1
