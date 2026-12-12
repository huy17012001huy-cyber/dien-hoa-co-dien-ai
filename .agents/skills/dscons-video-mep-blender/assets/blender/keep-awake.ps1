# Keep Windows from idle-sleeping while Blender renders (a power request, as a video player makes; no setting changes).
# Ends by itself once no blender.exe has run for 10 minutes.
Add-Type -Name Power -Namespace Win -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
$idle = 0
while ($idle -lt 10) {
  [Win.Power]::SetThreadExecutionState(0x80000001) | Out-Null   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
  if (Get-Process blender -ErrorAction SilentlyContinue) { $idle = 0 } else { $idle++ }
  Start-Sleep -Seconds 60
}
[Win.Power]::SetThreadExecutionState(0x80000000) | Out-Null
