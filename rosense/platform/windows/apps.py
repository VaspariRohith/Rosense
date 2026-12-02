"""Local configuration and Windows application activation."""
from rosense.paths import PROJECT_ROOT

import ctypes
from ctypes import wintypes as W
import json
import os
import ntpath
from pathlib import Path
import subprocess
import sys
from time import monotonic
if sys.platform == 'win32':
    import winreg

CONFIG = (PROJECT_ROOT / ('local_settings.macos.json' if sys.platform == 'darwin' else 'local_settings.json'))


def discover_windows_apps():
    """Use registered display names, not assumptions about package-ID branding."""
    try:
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-Command',
             "Get-StartApps | Where-Object { $_.Name -in 'ChatGPT','Claude','Outlook' } | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        entries = json.loads(result.stdout or '[]') if result.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return {}
    if isinstance(entries, dict):
        entries = [entries]
    found = {}
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        name, app_id = entry.get('Name'), entry.get('AppID')
        if (isinstance(name, str) and name.casefold() in ('chatgpt', 'claude', 'outlook')
                and isinstance(app_id, str) and app_id.strip()):
            found[name.casefold()] = 'shell:AppsFolder\\' + app_id
    return found


def refresh_native_targets(applications, discovered):
    """Upgrade old generated web fallbacks, preserving explicit custom targets."""
    changed = False
    fallbacks = {'chatgpt': 'https://chatgpt.com', 'claude': 'https://claude.ai',
                 'outlook': 'outlook:'}
    for name, launch in discovered.items():
        target = applications.get(name)
        if not isinstance(target, dict):
            continue
        current = target.get('target', '')
        generated = target.get('discovered_target')
        if (current.rstrip('/').casefold() == fallbacks.get(name, '').casefold()
                or (generated and current == generated)):
            if current != launch or generated != launch:
                target.update(target=launch, discovered_target=launch)
                changed = True
    return changed


def load_settings():
    defaults = {
        'window_triple_press_ms': 600,
        'switch_initial_delay_ms': 650,
        'switch_repeat_interval_ms': 350,
        'snip_open_delay_ms': 800,
        'right_stick_deadzone': .15,
        'right_stick_speed': 1400,
        'right_stick_acceleration': 1.6,
        'applications': {
            'chatgpt': {'target': 'https://chatgpt.com', 'titles': ['ChatGPT']},
            'claude': {'target': 'https://claude.ai', 'titles': ['Claude']},
            'browser': {'target': 'https://www.google.com', 'titles': []},
            'outlook': {'target': 'outlook:', 'titles': ['Outlook']},
            'explorer': {'target': 'explorer.exe', 'titles': [], 'classes': ['CabinetWClass']},
            'right': {'target': '', 'titles': []},
        },
    }
    if sys.platform == 'darwin':
        defaults['applications'] = {
            'chatgpt': {'target': 'ChatGPT'}, 'claude': {'target': 'Claude'},
            'browser': {'target': 'https://www.google.com'},
            'outlook': {'target': 'Microsoft Outlook'},
            'explorer': {'target': 'Finder'}, 'right': {'target': ''},
        }
    existing = CONFIG.exists()
    if existing:
        saved = json.loads(CONFIG.read_text(encoding='utf-8'))
        applications = saved.pop('applications', {})
        defaults.update(saved)
        defaults['applications'].update(applications)
    if sys.platform == 'win32':
        # Refresh on every startup, including existing settings and newly installed apps.
        changed = refresh_native_targets(defaults['applications'], discover_windows_apps())
    else:
        changed = False
    if not existing and sys.platform == 'win32':
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r'Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice') as key:
                progid = winreg.QueryValueEx(key, 'ProgId')[0]
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r'\shell\open\command') as key:
                command = winreg.QueryValueEx(key, '')[0]
            executable = command.split('"')[1] if command.startswith('"') else command.split()[0]
            if Path(executable).is_file():
                defaults['applications']['browser']['target'] = executable
                stem = Path(executable).stem.lower()
                browser_title = {'msedge': 'Microsoft Edge', 'chrome': 'Google Chrome',
                                 'brave': 'Brave', 'firefox': 'Mozilla Firefox'}.get(stem, stem)
                defaults['applications']['browser']['titles'] = [browser_title]
        except OSError:
            pass
    for name, low, high in (
        ('snip_open_delay_ms', 200, 3000),
        ('window_triple_press_ms', 300, 1200),
        ('switch_initial_delay_ms', 300, 2000), ('switch_repeat_interval_ms', 150, 1500),
        ('right_stick_deadzone', .05, .4), ('right_stick_speed', 100, 4000),
        ('right_stick_acceleration', 1, 3),
    ):
        value = defaults[name]
        if not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError(f'{name} must be between {low} and {high} in {CONFIG}')
    if not existing or changed:
        temporary = CONFIG.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(defaults, indent=2), encoding='utf-8')
        temporary.replace(CONFIG)
    return defaults


class Applications:
    def __init__(self, settings):
        self.targets = settings['applications']
        self.last_launch = {}
        self.notice = ''
        self.user32 = ctypes.WinDLL('user32', use_last_error=True)
        self.kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        self.callback_type = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        signatures = {
            'EnumWindows': ([self.callback_type, W.LPARAM], W.BOOL),
            'IsWindowVisible': ([W.HWND], W.BOOL),
            'GetWindowTextW': ([W.HWND, W.LPWSTR, ctypes.c_int], ctypes.c_int),
            'GetClassNameW': ([W.HWND, W.LPWSTR, ctypes.c_int], ctypes.c_int),
            'ShowWindowAsync': ([W.HWND, ctypes.c_int], W.BOOL),
            'SetForegroundWindow': ([W.HWND], W.BOOL),
            'AllowSetForegroundWindow': ([W.DWORD], W.BOOL),
            'IsIconic': ([W.HWND], W.BOOL),
            'GetWindowThreadProcessId': ([W.HWND, ctypes.POINTER(W.DWORD)], W.DWORD),
            'GetForegroundWindow': ([], W.HWND),
            'GetShellWindow': ([], W.HWND),
            'GetDesktopWindow': ([], W.HWND),
            'IsWindow': ([W.HWND], W.BOOL),
            'PostMessageW': ([W.HWND, W.UINT, W.WPARAM, W.LPARAM], W.BOOL),
        }
        for name, (arguments, result) in signatures.items():
            function = getattr(self.user32, name)
            function.argtypes, function.restype = arguments, result
        self.kernel32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        self.kernel32.OpenProcess.restype = W.HANDLE
        self.kernel32.QueryFullProcessImageNameW.argtypes = [
            W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
        self.kernel32.QueryFullProcessImageNameW.restype = W.BOOL
        self.kernel32.CloseHandle.argtypes = [W.HANDLE]
        self.kernel32.CloseHandle.restype = W.BOOL

    def capture_window(self):
        window = self.user32.GetForegroundWindow()
        if not window or window in (self.user32.GetShellWindow(), self.user32.GetDesktopWindow()):
            return None
        process_id = W.DWORD()
        self.user32.GetWindowThreadProcessId(window, ctypes.byref(process_id))
        return (window, process_id.value)

    def control_window(self, action, target, shortcut=None):
        if not self.user32.IsWindow(target[0]) or self.capture_window() != target:
            self.notice = 'Window action canceled because focus changed'
            return
        if action == 'minimize':
            self.user32.ShowWindowAsync(target[0], 6)
        elif action == 'close':
            if not self.user32.PostMessageW(target[0], 0x0010, 0, 0):
                raise ctypes.WinError(ctypes.get_last_error())
        self.notice = f'Window {action} requested'

    def window_executable(self, window):
        process_id = W.DWORD()
        self.user32.GetWindowThreadProcessId(window, ctypes.byref(process_id))
        handle = self.kernel32.OpenProcess(0x1000, False, process_id.value)
        if not handle:
            return ''
        try:
            buffer = ctypes.create_unicode_buffer(32768)
            size = W.DWORD(len(buffer))
            if self.kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return buffer.value
            return ''
        finally:
            self.kernel32.CloseHandle(handle)

    def activate(self, name):
        target = self.targets.get(name, {})
        if not target.get('target'):
            return
        matches = []
        def visit(window, unused):
            if not self.user32.IsWindowVisible(window):
                return True
            title = ctypes.create_unicode_buffer(1024)
            classname = ctypes.create_unicode_buffer(256)
            self.user32.GetWindowTextW(window, title, len(title))
            self.user32.GetClassNameW(window, classname, len(classname))
            clean_title = title.value.translate(dict.fromkeys(map(ord, '\u200b\u200e\u200f\ufeff')))
            native_chatgpt = name == 'chatgpt' and not target['target'].startswith(('https://', 'http://'))
            if native_chatgpt:
                # A browser tab titled ChatGPT must never impersonate the desktop app.
                expected = ntpath.basename(target['target']) if target['target'].casefold().endswith('.exe') else 'chatgpt.exe'
                if ntpath.basename(self.window_executable(window)).casefold() == expected.casefold():
                    matches.append(window)
                return True
            browser_process = (name == 'browser' and bool(title.value)
                               and os.path.normcase(self.window_executable(window)) ==
                               os.path.normcase(target['target']))
            if (browser_process
                    or any(text.casefold() in clean_title.casefold() for text in target.get('titles', []))
                    or classname.value in target.get('classes', [])):
                matches.append(window)
            return True
        self.user32.EnumWindows(self.callback_type(visit), 0)
        if matches:
            window = matches[0]
            if self.user32.IsIconic(window):
                self.user32.ShowWindowAsync(window, 9)
            focused = self.user32.SetForegroundWindow(window)
            self.notice = f'{name}: focused' if focused else f'{name}: Windows blocked focus; use Create'
            return
        now = monotonic()
        if now - self.last_launch.get(name, -10) < 3:
            return
        self.last_launch[name] = now
        launch = target['target']
        if launch.startswith('shell:AppsFolder\\'):
            subprocess.Popen(['explorer.exe', launch], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        else:
            os.startfile(launch)
        self.notice = f'{name}: launch requested'
