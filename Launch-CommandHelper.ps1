param([string]$Python, [string]$Script, [string]$Port, [string]$Token)
$ErrorActionPreference = 'Stop'
# Explorer's desktop COM object starts the helper at the signed-in user's
# normal integrity level, even when the mapper is elevated. Do not fall back
# to launching an elevated transcript window.
$shell = New-Object -ComObject Shell.Application
$desktop = $shell.Windows().FindWindowSW(0, 0, 8, 0, 1)
if ($null -eq $desktop) { throw 'The normal Windows desktop is unavailable.' }
$arguments = '"{0}" --port {1} --token {2}' -f $Script, $Port, $Token
$desktop.Document.Application.ShellExecute($Python, $arguments, (Split-Path -Parent $Script), 'open', 1)
