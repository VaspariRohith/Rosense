"""Native desktop actions, run by the normal-permission command helper only."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from time import monotonic
from urllib.parse import quote_plus

from rosense.commands.parser import Application, Catalogue, CommandError, normal

BROWSERS = {'msedge.exe', 'chrome.exe', 'firefox.exe', 'brave.exe', 'safari',
            'microsoft edge', 'google chrome', 'firefox', 'brave browser'}
PROCESSES = {'microsoft edge': 'msedge.exe', 'google chrome': 'chrome.exe',
             'firefox': 'firefox.exe', 'brave': 'brave.exe', 'brave browser': 'brave.exe',
             'microsoft word': 'winword.exe', 'word': 'winword.exe', 'microsoft excel': 'excel.exe',
             'excel': 'excel.exe', 'notepad': 'notepad.exe', 'surfshark': 'surfshark.exe',
             'chatgpt': 'chatgpt.exe', 'claude': 'claude.exe', 'explorer': 'explorer.exe'}


def discover_apps():
    if sys.platform == 'darwin':
        for base in (Path('/Applications'), Path.home()/'Applications', Path('/System/Applications'),
                     Path('/System/Applications/Utilities'), Path('/System/Library/CoreServices')):
            if base.exists():
                for path in base.glob('*.app'):
                    yield Application(path.stem, str(path), path.stem.casefold())
        return
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
        "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); Get-StartApps | ConvertTo-Json -Compress"],
        capture_output=True, encoding='utf-8', timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise CommandError('Windows app discovery failed. Use an application alias or try Refresh apps again.')
    entries = json.loads(result.stdout or '[]')
    if isinstance(entries, dict):
        entries = [entries]
    for item in entries:
        name, identity = item.get('Name'), item.get('AppID')
        if isinstance(name, str) and isinstance(identity, str):
            yield Application(name, 'shell:AppsFolder\\'+identity, PROCESSES.get(normal(name), ''))
    # App Paths provide concrete executable identities for browser/Office focus.
    import winreg
    for executable, name in (('msedge.exe', 'Microsoft Edge'), ('chrome.exe', 'Google Chrome'),
                             ('firefox.exe', 'Firefox'), ('brave.exe', 'Brave'),
                             ('winword.exe', 'Microsoft Word'), ('excel.exe', 'Microsoft Excel')):
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, 'Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\'+executable) as key:
                    path = str(winreg.QueryValueEx(key, '')[0]).strip('"')
                if Path(path).is_file():
                    yield Application(name, path, executable)
                    break
            except OSError:
                pass
    yield Application('Notepad', str(Path(os.environ['WINDIR'])/'System32/notepad.exe'), 'notepad.exe')
    yield Application('Explorer', 'explorer.exe', 'explorer.exe')


class DesktopActions:
    def __init__(self, settings):
        self.settings = settings
        self.catalogue = Catalogue(self.discover, settings)
        self.cancelled = threading.Event()
        if sys.platform == 'darwin':
            from rosense.platform.macos.input import MacInput
            from rosense.platform.macos.apps import MacApplications
            self.input = MacInput()
            self.input.check_access()
            self.windows = MacApplications({'applications': {}})
        else:
            from rosense.platform.windows.input import WindowsInput
            from rosense.platform.windows.apps import Applications
            self.input = WindowsInput()
            self.windows = Applications({'applications': {}})

    @staticmethod
    def discover():
        # Prefer concrete paths over a second Start-menu registration for the same known app.
        entries = list(discover_apps())
        concrete = {normal(e.name) for e in entries if not e.target.startswith('shell:')}
        processes = {e.process for e in entries if e.process and not e.target.startswith('shell:')}
        return [e for e in entries if not e.target.startswith('shell:') or
                (normal(e.name) not in concrete and e.process not in processes)]

    def check(self):
        if self.cancelled.is_set():
            raise CommandError('Command cancelled.')

    def wait(self, seconds):
        if self.cancelled.wait(seconds):
            self.check()

    def identity(self, window):
        if sys.platform == 'darwin':
            result = subprocess.run(['osascript', '-e',
                'on run argv\ntell application "System Events" to get name of first application process whose unix id is (item 1 of argv as integer)\nend run',
                str(window)], capture_output=True, text=True, timeout=3)
            return result.stdout.strip().casefold()
        import ntpath
        return ntpath.basename(self.windows.window_executable(window[0])).casefold()

    def matches(self, window, entry):
        if not window:
            return False
        path = Path(entry.target)
        process = entry.process or ((path.stem if sys.platform == 'darwin' else path.name).casefold()
                                    if not entry.target.startswith('shell:') else '')
        if process and not entry.target.casefold().endswith('.lnk'):
            return self.identity(window) == process
        # Store app identity, independent of window title or document names.
        from ctypes import wintypes as W
        pid = W.DWORD(window[1])
        handle = self.windows.kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            query = self.windows.kernel32.GetApplicationUserModelId
            query.argtypes = [W.HANDLE, ctypes.POINTER(W.UINT), W.LPWSTR]
            query.restype = W.LONG
            size = W.UINT(512)
            value = ctypes.create_unicode_buffer(size.value)
            return (query(handle, ctypes.byref(size), value) == 0 and
                    value.value.casefold() == entry.target.removeprefix('shell:AppsFolder\\').casefold())
        finally:
            self.windows.kernel32.CloseHandle(handle)

    def focus_window(self, window):
        self.check()
        owner = self.windows.capture_window()
        if owner == window:
            return
        if sys.platform == 'darwin':
            result = subprocess.run(['osascript', '-e',
                'on run argv\ntell application "System Events" to set frontmost of first application process whose unix id is (item 1 of argv as integer) to true\nend run',
                str(window)], capture_output=True, timeout=3)
            if result.returncode:
                raise CommandError('macOS blocked app activation. Check Accessibility/Automation permissions and retry.')
        else:
            if not self.windows.user32.IsWindow(window[0]):
                raise CommandError('The original window has closed.')
            if self.windows.user32.IsIconic(window[0]):
                self.windows.user32.ShowWindowAsync(window[0], 9)
            self.windows.user32.AllowSetForegroundWindow(window[1])
        for attempt in range(3):
            self.check()
            current = self.windows.capture_window()
            if current == window:
                return
            if current is not None and current != owner:
                raise CommandError('Focus changed while selecting the app. No follow-up keys were sent; retry from the intended app.')
            if sys.platform == 'win32':
                self.windows.user32.SetForegroundWindow(window[0])
            self.wait(.12)
        if self.windows.capture_window() != window:
            raise CommandError('The system blocked foreground activation. Click the target app, then retry; no follow-up keys were sent.')

    def find(self, entry):
        if sys.platform == 'darwin':
            # open -a activates an existing app without requesting a new window.
            return None
        from ctypes import wintypes as W
        matches = []
        def visit(hwnd, unused):
            if self.windows.user32.IsWindowVisible(hwnd):
                title = ctypes.create_unicode_buffer(512)
                self.windows.user32.GetWindowTextW(hwnd, title, len(title))
                pid = W.DWORD()
                self.windows.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                window = (hwnd, pid.value)
                if title.value and self.matches(window, entry):
                    matches.append(window)
            return True
        self.windows.user32.EnumWindows(self.windows.callback_type(visit), 0)
        return matches[0] if matches else None

    def activate(self, entry):
        self.check()
        found = self.find(entry)
        if found:
            self.focus_window(found)
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', '-a', entry.target])
        elif entry.target.startswith('shell:'):
            subprocess.Popen(['explorer.exe', entry.target], creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.startfile(entry.target)
            if entry.target.casefold().endswith('.lnk'):
                # A game shortcut can launch a launcher and a second process.
                # Opening is supported; follow-up keys require a known app identity.
                return None
        end = monotonic()+10
        stable = None
        stable_at = None
        focus_requested = found
        while monotonic() < end:
            self.check()
            window = self.windows.capture_window()
            if self.matches(window, entry):
                if window != stable:
                    stable, stable_at = window, monotonic()
                elif monotonic()-stable_at >= .15:
                    return window
            else:
                if stable is not None:
                    raise CommandError('App focus changed before it was ready. No follow-up keys were sent.')
                stable = None
                if sys.platform == 'win32' and focus_requested is None:
                    candidate = self.find(entry)
                    if candidate:
                        self.focus_window(candidate)
                        focus_requested = candidate
            self.wait(.05)
        raise CommandError('App launch requested, but focus could not be verified. No follow-up keys were sent.')

    def guard(self, window):
        self.check()
        if self.windows.capture_window() != window:
            raise CommandError('Command stopped because window focus changed.')
        if not self.input.modifiers_clear():
            raise CommandError('Release physical keyboard modifiers and try again.')

    def pulse(self, window, keys):
        self.guard(window)
        owned = []
        try:
            for key in keys:
                self.check()
                # Include the attempted key in cleanup even if the adapter raises.
                owned.append(key)
                self.input('key', key, True)
        finally:
            errors = []
            for key in reversed(owned):
                try:
                    self.input('key', key, False)
                except OSError as error:
                    errors.append(error)
            if errors:
                raise errors[0]

    def text(self, window, text):
        self.guard(window)
        self.input.type_text(text, lambda: self.guard(window))

    def browser(self, requested, origin):
        if requested == 'browser' and origin and self.identity(origin) in BROWSERS:
            self.focus_window(origin)
            end = monotonic()+2
            while self.windows.capture_window() != origin and monotonic() < end:
                self.wait(.05)
            self.guard(origin)
            return origin
        name = requested
        if requested == 'browser':
            name = self.settings.get('browser')
            if not name and sys.platform == 'darwin' and self.windows.browser_application:
                name = Path(self.windows.browser_application).stem
            if not name and sys.platform == 'win32':
                import winreg
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r'Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice') as key:
                        progid = winreg.QueryValueEx(key, 'ProgId')[0].casefold()
                    name = next((browser for marker, browser in (
                        ('msedge', 'edge'), ('chrome', 'chrome'), ('firefox', 'firefox'), ('brave', 'brave'))
                        if marker in progid), '')
                except OSError:
                    pass
            if not name:
                raise CommandError('Choose a default browser in Command settings.')
        return self.activate(self.catalogue.resolve(name))

    def editor(self, requested, origin):
        if requested == 'textedit' and sys.platform != 'darwin':
            raise CommandError('TextEdit is a Mac application. Say “Open a new tab in Notepad” on Windows.')
        name = 'TextEdit' if sys.platform == 'darwin' else 'Notepad'
        entry = self.catalogue.resolve(name)
        if origin and self.matches(origin, entry):
            self.focus_window(origin)
            end = monotonic()+2
            while self.windows.capture_window() != origin and monotonic() < end:
                self.wait(.05)
            self.guard(origin)
            return origin
        return self.activate(entry)

    def editor_document(self, command, origin):
        window = self.editor(command.app, origin)
        if sys.platform != 'darwin':
            # Modern Windows Notepad: Ctrl+N adds a tab; Ctrl+Shift+N opens a window.
            keys = ('CTRL', 'N') if command.action == 'new_tab' else ('CTRL', 'SHIFT', 'N')
            self.pulse(window, keys)
        elif command.action == 'new_window':
            # Option+Command+N explicitly bypasses macOS's Prefer tabs setting.
            self.pulse(window, ('ALT', 'CMD', 'N'))
        else:
            # Command+T is Show Fonts in TextEdit. Use its native File menu instead.
            self.guard(window)
            result = subprocess.run(['osascript', '-e',
                'on run argv\ntell application "System Events"\n'
                'tell first application process whose unix id is (item 1 of argv as integer)\n'
                'if not frontmost then error "TextEdit lost focus"\n'
                'click menu item "New Tab" of menu "File" of menu bar item "File" of menu bar 1\n'
                'end tell\nend tell\nend run', str(window)],
                capture_output=True, text=True, timeout=4)
            if result.returncode:
                raise CommandError('TextEdit did not expose File → New Tab. Show its tab bar and use an English menu, or request a new window.')
        return 'New editor '+('tab' if command.action == 'new_tab' else 'window')+' requested.'

    def execute(self, command, origin=None):
        self.check()
        modifier = 'CMD' if sys.platform == 'darwin' else 'CTRL'
        if command.action in ('new_tab', 'new_window'):
            editor = command.app in ('notepad', 'textedit')
            current_editor = (command.app == 'current' and origin and
                              self.identity(origin) in ('notepad.exe', 'textedit'))
            if editor or current_editor:
                return self.editor_document(command, origin)
            if command.app not in ('current', 'browser'):
                raise CommandError('Tab/window commands currently support Notepad, TextEdit and your browser.')
        if command.action == 'open':
            if normal(command.argument) in ('browser', 'my browser', 'the browser'):
                self.browser('browser', origin)
            else:
                self.activate(self.catalogue.resolve(command.argument))
            return 'Application activation requested.'
        if command.action == 'file':
            target = self.settings['files'].get(normal(command.argument))
            if not target or not Path(target).expanduser().is_file():
                raise CommandError('File alias not found. Add it in Command settings.')
            path = Path(target).expanduser().resolve()
            if path.suffix.casefold() not in ('.docx', '.xlsx', '.doc', '.xls', '.txt', '.pdf', '.csv', '.pptx'):
                raise CommandError('That file type is not enabled for voice opening.')
            if sys.platform == 'darwin':
                subprocess.Popen(['open', str(path)])
            else:
                os.startfile(str(path))
            return 'File opening requested.'
        if command.action == 'new_document':
            window = self.activate(self.catalogue.resolve(command.app))
            self.pulse(window, (modifier, 'N'))
            return 'New blank document requested.'
        if command.action.startswith('vpn_'):
            if sys.platform != 'win32':
                raise CommandError('Surfshark connection control is currently Windows-only. “Open Surfshark” works on Mac.')
            window = self.activate(self.catalogue.resolve('surfshark'))
            from rosense.commands.surfshark import run
            return run(command, window, self)
        window = self.browser('browser' if command.app == 'current' else command.app, origin)
        if command.action == 'new_tab':
            self.pulse(window, (modifier, 'T'))
        elif command.action == 'new_window':
            self.pulse(window, (modifier, 'N'))
        elif command.action == 'history':
            browser = self.identity(window)
            if browser == 'safari':
                self.pulse(window, ('CMD', 'Y'))
            elif browser == 'firefox.exe' or browser == 'firefox':
                self.pulse(window, (modifier, 'SHIFT', 'H'))
            else:
                url = 'edge://history/all' if 'edge' in browser else 'chrome://history/'
                self.navigate(window, modifier, url)
        elif command.action == 'search':
            self.navigate(window, modifier, 'https://www.google.com/search?q='+quote_plus(command.argument))
        elif command.action == 'duplicate_tab':
            if sys.platform == 'win32' and self.identity(window) == 'msedge.exe':
                self.pulse(window, ('CTRL', 'SHIFT', 'K'))
            else:
                raise CommandError('Duplicate-tab command is currently supported in Edge on Windows.')
        else:
            raise CommandError('Unknown desktop action.')
        return 'Browser action sent.'

    def navigate(self, window, modifier, url):
        self.pulse(window, (modifier, 'T'))
        self.wait(.15)
        self.pulse(window, (modifier, 'L'))
        self.text(window, url)
        self.pulse(window, ('ENTER',))
