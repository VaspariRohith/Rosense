param([string]$Python, [switch]$SkipArtwork, [switch]$SkipControllerCheck)
$ErrorActionPreference = 'Stop'
$version = '3.4.20'
$archiveHash = '368BED8B24E44AD9EA372990814F2343FCFB9E468ABB7F8F4A3BC146C7304752'
$dllHash = '66844F10251CC1C10619ED5D8E4E3224F564900EE6D69BA87D63DE782ADDAE40'
function Get-RoSenseHash([string]$Path) {
    $digest = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try { return [BitConverter]::ToString($digest.ComputeHash($stream)).Replace('-', '') }
    finally { $stream.Dispose(); $digest.Dispose() }
}
$probe = "import sys, platform, tkinter, json; assert sys.version_info >= (3, 12) and sys.maxsize > 2**32 and platform.machine().upper() == 'AMD64'; print(json.dumps(sys.executable))"
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not $Python -and (Test-Path '.python-path')) {
        $Python = Get-Content '.python-path' -TotalCount 1 -Encoding UTF8
    }
    if ($Python) {
        $interpreter = (& $Python -c $probe) | ConvertFrom-Json
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        $interpreter = (& py -3 -c $probe) | ConvertFrom-Json
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $interpreter = (& python -c $probe) | ConvertFrom-Json
    } else {
        throw 'Install x64 Python 3.12+ with Tcl/Tk or pass -Python with its executable path.'
    }
    if ($LASTEXITCODE -ne 0 -or -not $interpreter -or -not (Test-Path -LiteralPath $interpreter -PathType Leaf)) {
        throw 'A working x64 Python 3.12+ with Tcl/Tk is required.'
    }
    if (Test-Path 'SDL3.dll') {
        if ((Get-RoSenseHash (Join-Path $PSScriptRoot 'SDL3.dll')) -ne $dllHash) {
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
            if ((Get-RoSenseHash $archive) -ne $archiveHash) {
                throw 'Official SDL archive SHA-256 mismatch.'
            }
            $runtime = Join-Path $temp 'runtime'
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [IO.Compression.ZipFile]::ExtractToDirectory($archive, $runtime)
            $dll = Join-Path $runtime 'SDL3.dll'
            if ((Get-RoSenseHash $dll) -ne $dllHash) {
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
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the Python dependencies. Check the preceding pip error.' }
    & $interpreter -c 'import PIL, pywinauto, pythoncom'
    if ($LASTEXITCODE -ne 0) { throw 'A required Python/native dependency could not be imported.' }
    if (-not $SkipArtwork) { & $interpreter -m rosense.controller.artwork }
    & $interpreter -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed.' }
    & $interpreter -m compileall -q -x '[.]runtime|[.]git|[.]venv' .
    if ($LASTEXITCODE -ne 0) { throw 'Syntax checks failed.' }
    if ($SkipControllerCheck) {
        & $interpreter -c 'import ctypes; from pathlib import Path; lib=ctypes.CDLL(str(Path(''SDL3.dll'').resolve())); lib.SDL_GetVersion.restype=ctypes.c_int; assert lib.SDL_GetVersion()==3_004_020; print(''SDL version verified; controller initialization skipped.'')'
    } else {
        & $interpreter -c 'from rosense.controller.sdl import SDL; sdl = SDL(); sdl.close()'
    }
    if ($LASTEXITCODE -ne 0) { throw 'SDL verification failed.' }

    [IO.File]::WriteAllLines((Join-Path $PSScriptRoot '.python-path'), [string[]]@($interpreter))
    Write-Host "RoSense setup complete in $PSScriptRoot. Double-click Launch.bat."
} finally {
    Pop-Location
}
