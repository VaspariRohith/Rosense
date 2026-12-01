"""Activate installed Mac applications, falling back to web apps when absent."""
from pathlib import Path
import ctypes
import subprocess
from time import monotonic


class MacApplications:
    def __init__(self, settings):
        self.targets = settings['applications']
        self.last_launch = {}
        self.notice = ''
        self.browser_application = None
        try:
            result = subprocess.run(
                ['osascript', '-l', 'JavaScript', '-e',
                 "ObjC.import('AppKit'); ObjC.unwrap($.NSWorkspace.sharedWorkspace."
                 "URLForApplicationToOpenURL($.NSURL.URLWithString('https://example.com')).path)"],
                capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and result.stdout.strip().endswith('.app'):
                self.browser_application = result.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass

    def capture_window(self):
        # NSWorkspace supplies the frontmost application without blocking on a subprocess.
        ctypes.CDLL('/System/Library/Frameworks/AppKit.framework/AppKit')
        objc = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        message = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
            ('objc_msgSend', objc))
        workspace = message(objc.objc_getClass(b'NSWorkspace'), objc.sel_registerName(b'sharedWorkspace'))
        application = message(workspace, objc.sel_registerName(b'frontmostApplication'))
        pid_message = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(
            ('objc_msgSend', objc))
        pid = pid_message(application, objc.sel_registerName(b'processIdentifier'))
        return pid or None

    def control_window(self, action, target, shortcut):
        if self.capture_window() != target:
            self.notice = 'Window action canceled because focus changed'
            return
        shortcut(('CMD', 'M' if action == 'minimize' else 'Q'))
        self.notice = f'Application {action} requested'

    def activate(self, name):
        target = self.targets.get(name, {}).get('target')
        if not target:
            return
        now = monotonic()
        if now - self.last_launch.get(name, -10) < 1:
            return
        self.last_launch[name] = now
        if name == 'browser' and '://' in target and self.browser_application:
            command = ['open', '-a', self.browser_application]
        elif name == 'browser' and '://' in target:
            self.notice = 'Could not identify the default browser; configure its application name'
            return
        elif '://' in target or target.startswith('mailto:'):
            command = ['open', target]
        else:
            roots = (Path('/Applications'), Path.home() / 'Applications',
                     Path('/System/Library/CoreServices'))
            installed = next((root / (target + '.app') for root in roots
                              if (root / (target + '.app')).exists()), None)
            fallback = {'chatgpt': 'https://chatgpt.com', 'claude': 'https://claude.ai',
                        'outlook': 'https://outlook.office.com'}
            if installed:
                command = ['open', '-a', str(installed)]
            elif name in fallback:
                command = ['open', fallback[name]]
            else:
                command = ['open', '-a', target]
        subprocess.Popen(command)
        self.notice = f'{name}: activation requested'
