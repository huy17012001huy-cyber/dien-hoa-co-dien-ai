# Keeps a render below normal priority while Revit (or a class) is using the machine: headless browsers, ffmpeg,
# the render_page.py workers and Blender. Stops by itself once the log holds the done line.
#   powershell -File yield-to-revit.ps1 -log studio/renders/blender/combined.log [-done "DONE combined"]
# The log path is passed in: Windows PowerShell 5 reads this file as ANSI, so it must not hold accented paths itself.
param([Parameter(Mandatory = $true)][string]$log, [string]$done = 'DONE combined')
if (-not (Test-Path -LiteralPath $log)) { "no log at $log"; exit 1 }
$seen = @{}
while (-not (Select-String -LiteralPath $log -Pattern $done -SimpleMatch -Quiet)) {
  Get-CimInstance Win32_Process | Where-Object {
    (($_.Name -eq 'chrome.exe' -or $_.Name -eq 'msedge.exe') -and $_.CommandLine -match '--headless') -or
    $_.Name -eq 'ffmpeg.exe' -or $_.Name -eq 'blender.exe' -or
    ($_.CommandLine -match 'render_page\.py' -and $_.Name -match 'node|python')
  } | ForEach-Object {
    try { $p = Get-Process -Id $_.ProcessId -ErrorAction Stop; if ($p.PriorityClass -ne 'BelowNormal') { $p.PriorityClass = 'BelowNormal'; $seen[$_.ProcessId] = $_.Name } } catch {}
  }
  Start-Sleep 20
}
"lowered $($seen.Count) processes: $(($seen.Values | Sort-Object -Unique) -join ', ')"
