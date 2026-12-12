# Keeps Blender at high priority while a render log has no done line (the machine's user asked for Blender first).
#   powershell -File priority-high.ps1 -log <log> [-done "DONE finish-tall"]
param([Parameter(Mandatory = $true)][string]$log, [string]$done = 'DONE finish-tall')
while (-not (Select-String -LiteralPath $log -Pattern $done -SimpleMatch -Quiet)) {
  Get-Process blender -ErrorAction SilentlyContinue | ForEach-Object { try { if ($_.PriorityClass -ne 'High') { $_.PriorityClass = 'High' } } catch {} }
  Start-Sleep 20
}
