[CmdletBinding()]
param([ValidateSet('Install','Remove','Status','Preview')][string]$Action='Status', [string]$ExpectedSid='')
$ErrorActionPreference='Stop'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
$sid=$identity.User.Value
$taskName="RoSense-$sid"
$taskPath='\'
$scriptPath=Join-Path $PSScriptRoot 'app.py'
if ($ExpectedSid -and $ExpectedSid -ne $sid) { throw 'Approve elevation with this Windows account; cross-account startup registration is not supported.' }

if ($Action -eq 'Status') {
    $task=Get-ScheduledTask -TaskPath $taskPath -TaskName $taskName -ErrorAction SilentlyContinue
    if ($task) { Write-Output 'RoSense startup is enabled (administrator, interactive, starts disabled).' }
    else { Write-Output 'RoSense startup is not installed.' }
    exit 0
}
if ($Action -eq 'Preview' -or $Action -eq 'Install') {
    $python=Get-Content -LiteralPath (Join-Path $PSScriptRoot '.python-path') -TotalCount 1 -Encoding UTF8
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Run Setup.bat first.' }
    $windowless=Join-Path (Split-Path -Parent $python) 'pythonw.exe'
    if (Test-Path -LiteralPath $windowless -PathType Leaf) { $python=$windowless }
    $arguments='"'+$scriptPath+'"'
}
if ($Action -eq 'Preview') {
    [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
    [pscustomobject]@{TaskName=$taskName;TaskPath=$taskPath;User=$sid;RunLevel='Highest';
        LogonType='Interactive';Execute=$python;Arguments=$arguments;WorkingDirectory=$PSScriptRoot;
        Trigger='Current user logon';StartsRemapping=$false;RestartsAfterExit=$false} | ConvertTo-Json
    exit 0
}
$admin=[Security.Principal.WindowsPrincipal]::new($identity).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    $parameters='-NoProfile -ExecutionPolicy Bypass -File "'+$PSCommandPath+'" -Action '+$Action+' -ExpectedSid '+$sid
    $child=Start-Process -FilePath powershell.exe -Verb RunAs -ArgumentList $parameters -WindowStyle Hidden -Wait -PassThru
    if ($child.ExitCode -ne 0) { throw 'Startup change failed or administrator approval was declined.' }
    Write-Output "RoSense startup change completed: $Action"
    exit 0
}
if ($Action -eq 'Remove') {
    if (Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $taskName -TaskPath $taskPath -Confirm:$false
    }
    Write-Output 'RoSense startup removed. Any currently open app can be closed normally.'
    exit 0
}
$taskAction=New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $PSScriptRoot
$trigger=New-ScheduledTaskTrigger -AtLogOn -User $sid
$principal=New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Highest
$settings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $taskName -TaskPath $taskPath -Action $taskAction -Trigger $trigger `
    -Principal $principal -Settings $settings -Description 'RoSense interactive controller app. Starts disabled; closing stops remapping. No automatic restart.' -Force | Out-Null
Write-Output 'RoSense will open at your next sign-in with administrator input access. Enable productivity mode when needed.'
