param([long]$WindowHandle, [int]$ParentProcessId, [switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class RoSenseCancelWindow {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr window);
}
'@

function Test-Target {
    return ([RoSenseCancelWindow]::IsWindow([IntPtr]$WindowHandle) -and
        ($CheckOnly -or [RoSenseCancelWindow]::GetForegroundWindow().ToInt64() -eq $WindowHandle) -and
        $null -ne (Get-Process -Id $ParentProcessId -ErrorAction SilentlyContinue))
}

if (-not (Test-Target)) { Write-Output 'Chat cancellation skipped because focus changed'; exit }
$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$WindowHandle)
$documentCondition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Document)
$documents = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $documentCondition)
$chatDocument = $null
foreach ($document in $documents) {
    $pattern = $null
    $url = ''
    if ($document.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$pattern)) {
        $url = [string]$pattern.Current.Value
    } elseif ($document.TryGetCurrentPattern([System.Windows.Automation.LegacyIAccessiblePattern]::Pattern, [ref]$pattern)) {
        $url = [string]$pattern.Current.Value
    }
    if ($url -match '^https://(chatgpt\.com|chat\.openai\.com)(/|$)') {
        $chatDocument = $document
        break
    }
}
if ($null -eq $chatDocument) {
    Write-Output 'Escape sent; foreground window is not an accessible ChatGPT page'
    exit
}
$buttonCondition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Button)
$buttons = $chatDocument.FindAll([System.Windows.Automation.TreeScope]::Descendants, $buttonCondition)
foreach ($button in $buttons) {
    if ($button.Current.Name -cin @('Stop generating', 'Stop streaming', 'Stop response', 'Stop') -and
        $button.Current.IsEnabled -and -not $button.Current.IsOffscreen) {
        $invoke = $null
        if ($button.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$invoke)) {
            if ($CheckOnly) { Write-Output 'ChatGPT page verified; Stop button is available'; exit }
            if (-not (Test-Target)) { Write-Output 'Chat cancellation skipped because focus changed'; exit }
            $invoke.Invoke()
            Write-Output 'ChatGPT Stop button activated'
            exit
        }
    }
}
Write-Output 'ChatGPT page verified; no active Stop button found'
