"""Windows elevation and read-only integrity checks; never weaken UAC policy."""
from rosense.paths import PROJECT_ROOT

import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess
import sys


def is_elevated():
    shell = C.WinDLL('shell32', use_last_error=True)
    shell.IsUserAnAdmin.argtypes = []
    shell.IsUserAnAdmin.restype = W.BOOL
    return bool(shell.IsUserAnAdmin())


def request_administrator():
    """Restart this application through the normal Windows consent prompt."""
    script = PROJECT_ROOT / 'app.py'
    python = Path(sys.executable)
    windowless = python.with_name('pythonw.exe')
    if windowless.is_file():
        python = windowless
    shell = C.WinDLL('shell32', use_last_error=True)
    launch = shell.ShellExecuteW
    launch.argtypes = [W.HWND, W.LPCWSTR, W.LPCWSTR, W.LPCWSTR, W.LPCWSTR, C.c_int]
    launch.restype = C.c_void_p
    result = launch(None, 'runas', str(python), subprocess.list2cmdline([str(script)]),
                    str(script.parent), 1)
    if not result or result <= 32:
        raise OSError('Administrator launch was declined or failed. Approve the Windows '
                      'prompt to control Task Manager, or use Launch-Standard.bat.')


class WindowsIntegrity:
    def __init__(self):
        self.user = C.WinDLL('user32', use_last_error=True)
        self.kernel = C.WinDLL('kernel32', use_last_error=True)
        self.security = C.WinDLL('advapi32', use_last_error=True)
        for library, name, result, args in (
            (self.user, 'GetForegroundWindow', W.HWND, []),
            (self.user, 'GetWindowThreadProcessId', W.DWORD, [W.HWND, C.POINTER(W.DWORD)]),
            (self.kernel, 'GetCurrentProcess', W.HANDLE, []),
            (self.kernel, 'OpenProcess', W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]),
            (self.kernel, 'CloseHandle', W.BOOL, [W.HANDLE]),
            (self.security, 'OpenProcessToken', W.BOOL, [W.HANDLE, W.DWORD, C.POINTER(W.HANDLE)]),
            (self.security, 'GetTokenInformation', W.BOOL,
             [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)]),
            (self.security, 'GetSidSubAuthorityCount', C.POINTER(C.c_ubyte), [C.c_void_p]),
            (self.security, 'GetSidSubAuthority', C.POINTER(W.DWORD), [C.c_void_p, W.DWORD]),
        ):
            function = getattr(library, name)
            function.restype, function.argtypes = result, args
        self.level = self.process_level(self.kernel.GetCurrentProcess())
        if self.level is None:
            raise OSError('Could not read RoSense input permissions')
        self.last_target = None
        self.allowed = False

    def process_level(self, process):
        token = W.HANDLE()
        if not self.security.OpenProcessToken(process, 0x0008, C.byref(token)):
            return None
        try:
            size = W.DWORD()
            self.security.GetTokenInformation(token, 25, None, 0, C.byref(size))
            if not size.value:
                return None
            label = C.create_string_buffer(size.value)
            if not self.security.GetTokenInformation(token, 25, label, size, C.byref(size)):
                return None
            sid = C.cast(label, C.POINTER(C.c_void_p))[0]
            count = self.security.GetSidSubAuthorityCount(sid)
            if not count or not count[0]:
                return None
            value = self.security.GetSidSubAuthority(sid, count[0]-1)
            return value[0] if value else None
        finally:
            self.kernel.CloseHandle(token)

    def foreground_allowed(self):
        window = self.user.GetForegroundWindow()
        if not window:
            # Includes transitions to the secure desktop, which RoSense cannot control.
            self.last_target = None
            return False
        pid = W.DWORD()
        self.user.GetWindowThreadProcessId(window, C.byref(pid))
        target = window, pid.value
        if target != self.last_target:
            process = self.kernel.OpenProcess(0x1000, False, pid)
            level = None
            if process:
                try:
                    level = self.process_level(process)
                finally:
                    self.kernel.CloseHandle(process)
            self.allowed = level is not None and level <= self.level
            self.last_target = target
        return self.allowed
