param([string]$Python, [string]$ProjectRoot, [string]$Port, [string]$Token)
$ErrorActionPreference = 'Stop'
# Explorer's desktop COM object starts the helper at the signed-in user's
# normal integrity level, even when the mapper is elevated. Do not fall back
# to launching an elevated transcript window.
$shell = New-Object -ComObject Shell.Application
$desktop = $shell.Windows().FindWindowSW(0, 0, 8, 0, 1)
if ($null -eq $desktop) { throw 'The normal Windows desktop is unavailable.' }
$arguments = '-m rosense.commands.helper --port {0} --token {1}' -f $Port, $Token
$desktop.Document.Application.ShellExecute($Python, $arguments, $ProjectRoot, 'open', 1)
