"""Install the pinned official universal SDL framework beside RoSense."""
import ctypes
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

VERSION = '3.4.20'
SHA256 = '36b7e4cefcf7d55d227b3df5e686f8f33ab34193173a976445d1b57c80009e44'
ROOT = Path(__file__).resolve().parent


def find_macos_framework(mount):
    """Choose the universal desktop slice, never an iOS/tvOS framework."""
    framework = Path(mount) / 'SDL3.xcframework' / 'macos-arm64_x86_64' / 'SDL3.framework'
    if not (framework / 'SDL3').is_file():
        raise RuntimeError('Official SDL disk image is missing its universal macOS framework: ' + str(framework))
    return framework


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-artwork', action='store_true', help='Use the built-in illustration; skip optional product-image downloads.')
    args = parser.parse_args()
    if sys.platform != 'darwin' or sys.version_info < (3, 12) or sys.maxsize < 2**32:
        raise SystemExit('Use macOS with 64-bit Python 3.12+ from python.org, including Tk.')
    import tkinter
    print(f'Python {sys.version.split()[0]}, Tk {tkinter.TkVersion}')
    framework = ROOT / 'SDL3.framework'
    if not framework.exists():
        with tempfile.TemporaryDirectory(prefix='rosense-sdl-') as directory:
            temporary = Path(directory)
            disk_image = temporary / 'SDL3.dmg'
            url = f'https://github.com/libsdl-org/SDL/releases/download/release-{VERSION}/SDL3-{VERSION}.dmg'
            with urllib.request.urlopen(url, timeout=60) as response, disk_image.open('wb') as output:
                shutil.copyfileobj(response, output)
            if hashlib.sha256(disk_image.read_bytes()).hexdigest() != SHA256:
                raise RuntimeError('Official SDL disk image SHA-256 mismatch')
            mount = temporary / 'mount'
            mount.mkdir()
            subprocess.run(['hdiutil', 'attach', '-readonly', '-nobrowse',
                            '-mountpoint', str(mount), str(disk_image)], check=True)
            try:
                source = find_macos_framework(mount)
                shutil.copytree(source, framework, symlinks=True)
                licenses = list(mount.glob('**/LICENSE.txt'))
                if licenses:
                    shutil.copyfile(licenses[0], ROOT / 'SDL-LICENSE.txt')
            finally:
                subprocess.run(['hdiutil', 'detach', str(mount)], check=True)
    library = ctypes.CDLL(str(framework / 'SDL3'))
    library.SDL_GetVersion.restype = ctypes.c_int
    if library.SDL_GetVersion() != 3_004_020:
        raise RuntimeError('Expected SDL 3.4.20')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
                   cwd=ROOT, check=True)
    if not args.skip_artwork:
        subprocess.run([sys.executable, '-m', 'rosense.controller.artwork'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                   cwd=ROOT, check=True)
    subprocess.run([sys.executable, '-m', 'compileall', '-q', '-x', r'[.]runtime|[.]git|[.]venv', '.'],
                   cwd=ROOT, check=True)
    (ROOT / '.python-path.macos').write_text(sys.executable, encoding='utf-8')
    print('Setup complete. Open Launch.command. Enable Accessibility for Terminal/Python.')
    print('Match Wispr Flow push-to-talk to Control+Option, or test the Fn option in RoSense.')


if __name__ == '__main__':
    main()
