param([string]$Python)
$ErrorActionPreference = 'Stop'
$version = '3.4.20'
$archiveHash = '368BED8B24E44AD9EA372990814F2343FCFB9E468ABB7F8F4A3BC146C7304752'
$dllHash = '66844F10251CC1C10619ED5D8E4E3224F564900EE6D69BA87D63DE782ADDAE40'
$probe = "import sys, platform, tkinter; assert sys.version_info >= (3, 12) and sys.maxsize > 2**32 and platform.machine().upper() == 'AMD64'; print(sys.executable)"
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not $Python -and (Test-Path '.python-path')) {
        $Python = Get-Content '.python-path' -TotalCount 1
    }
    if ($Python) {
        $interpreter = & $Python -c $probe
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        $interpreter = & py -3 -c $probe
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $interpreter = & python -c $probe
    } else {
        throw 'Install x64 Python 3.12+ with Tcl/Tk or pass -Python with its executable path.'
    }
    if ($LASTEXITCODE -ne 0 -or -not $interpreter -or -not (Test-Path -LiteralPath $interpreter -PathType Leaf)) {
        throw 'A working x64 Python 3.12+ with Tcl/Tk is required.'
    }
    if (Test-Path 'SDL3.dll') {
        if ((Get-FileHash -LiteralPath 'SDL3.dll').Hash -ne $dllHash) {
            throw 'The existing SDL3.dll does not match the pinned official runtime. Move it aside and rerun setup.'
        }
    }
    if (-not (Test-Path 'SDL3.dll') -or -not (Test-Path 'SDL-LICENSE.txt')) {
        $tempRoot = [IO.Path]::GetTempPath()
        $temp = Join-Path $tempRoot ('rosense-sdl-' + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $temp | Out-Null
        try {
            $archive = Join-Path $temp 'sdl.zip'
            $url = "https://github.com/libsdl-org/SDL/releases/download/release-$version/SDL3-$version-win32-x64.zip"
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
            if ((Get-FileHash -LiteralPath $archive).Hash -ne $archiveHash) {
                throw 'Official SDL archive SHA-256 mismatch.'
            }
            $runtime = Join-Path $temp 'runtime'
            Expand-Archive -LiteralPath $archive -DestinationPath $runtime
            $dll = Join-Path $runtime 'SDL3.dll'
            if ((Get-FileHash -LiteralPath $dll).Hash -ne $dllHash) {
                throw 'Official SDL DLL SHA-256 mismatch.'
            }
            if (-not (Test-Path 'SDL-LICENSE.txt')) {
                Copy-Item -LiteralPath (Join-Path $runtime 'LICENSE.txt') -Destination 'SDL-LICENSE.txt'
            }
            if (-not (Test-Path 'SDL3.dll')) {
                Copy-Item -LiteralPath $dll -Destination 'SDL3.dll'
            }
        } finally {
            $resolved = (Resolve-Path -LiteralPath $temp).Path
            $parent = (Resolve-Path -LiteralPath $tempRoot).Path.TrimEnd('\')
            if ((Split-Path -Parent $resolved).TrimEnd('\') -ieq $parent -and
                (Split-Path -Leaf $resolved) -like 'rosense-sdl-*') {
                Remove-Item -LiteralPath $resolved -Recurse -Force
            }
        }
    }

    & $interpreter -m pip install -r requirements.txt --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the controller artwork renderer.' }
    & $interpreter controller_art.py
    & $interpreter -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed.' }
    & $interpreter -m py_compile app.py diagnostics.py windows_access.py dictation_settings.py dictation_ui.py keycodes.py ui.py shortcut_guide.py controller_art.py controller_visual.py engine.py sdl_backend.py windows_input.py shortcuts.py chat_cancel.py
    if ($LASTEXITCODE -ne 0) { throw 'Syntax checks failed.' }
    & $interpreter -c 'from sdl_backend import SDL; sdl = SDL(); sdl.close()'
    if ($LASTEXITCODE -ne 0) { throw 'SDL could not initialize.' }

    [IO.File]::WriteAllLines((Join-Path $PSScriptRoot '.python-path'), [string[]]@($interpreter))
    Write-Host "RoSense setup complete in $PSScriptRoot. Double-click Launch.bat."
} finally {
    Pop-Location
}
