"""Bounded native accessibility helper for the foreground ChatGPT Stop button."""
from rosense.paths import PROJECT_ROOT, WINDOWS_SCRIPTS

import ctypes as C
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic
from urllib.parse import urlparse


class ChatCancel:
    def __init__(self, applications):
        self.applications = applications
        self.process = None
        self.started_at = 0

    def request(self):
        self.poll()
        if self.process is not None:
            return
        target = self.applications.capture_window()
        if target is None:
            return
        if sys.platform == 'win32':
            command = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                       '-File', str(WINDOWS_SCRIPTS / 'chat_cancel_windows.ps1'),
                       '-WindowHandle', str(target[0]), '-ParentProcessId', str(os.getpid())]
            options = {'creationflags': subprocess.CREATE_NO_WINDOW}
        else:
            command = [sys.executable, '-m', 'rosense.services.chat_cancel', '--mac-worker', str(target)]
            options = {'cwd': PROJECT_ROOT}
        self.process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True, **options)
        self.started_at = monotonic()
        self.applications.notice = 'Looking for the foreground ChatGPT Stop button'

    def poll(self):
        if self.process is None:
            return
        if self.process.poll() is not None:
            output, _ = self.process.communicate()
            self.applications.notice = output.strip() or 'Chat cancellation unavailable; Escape was sent'
            self.process = None
        elif monotonic() - self.started_at > 3:
            self.close()
            self.applications.notice = 'Chat cancellation timed out; Escape was sent'

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=1)


def mac_worker(pid):
    """Read only accessibility labels/URLs and press the matching Stop button."""
    from rosense.platform.macos.apps import MacApplications
    applications = MacApplications.__new__(MacApplications)
    if applications.capture_window() != pid:
        return 'Chat cancellation skipped because focus changed'
    ax = C.CDLL('/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices')
    cf = C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    signatures = {
        'CFStringCreateWithCString': (C.c_void_p, [C.c_void_p, C.c_char_p, C.c_uint32]),
        'CFStringGetCString': (C.c_bool, [C.c_void_p, C.c_char_p, C.c_long, C.c_uint32]),
        'CFGetTypeID': (C.c_ulong, [C.c_void_p]),
        'CFEqual': (C.c_bool, [C.c_void_p, C.c_void_p]),
        'CFStringGetTypeID': (C.c_ulong, []), 'CFURLGetTypeID': (C.c_ulong, []),
        'CFURLGetString': (C.c_void_p, [C.c_void_p]),
        'CFArrayGetCount': (C.c_long, [C.c_void_p]),
        'CFArrayGetValueAtIndex': (C.c_void_p, [C.c_void_p, C.c_long]),
        'CFRetain': (C.c_void_p, [C.c_void_p]), 'CFRelease': (None, [C.c_void_p]),
    }
    for name, (result, arguments) in signatures.items():
        function = getattr(cf, name)
        function.restype, function.argtypes = result, arguments
    ax.AXUIElementCreateApplication.argtypes = [C.c_int]
    ax.AXUIElementCreateApplication.restype = C.c_void_p
    ax.AXUIElementCopyAttributeValue.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p)]
    ax.AXUIElementCopyAttributeValue.restype = C.c_int
    ax.AXUIElementPerformAction.argtypes = [C.c_void_p, C.c_void_p]
    ax.AXUIElementPerformAction.restype = C.c_int
    attributes = {}
    application = ax.AXUIElementCreateApplication(pid)
    focused_window = None
    pending = []
    visited = 0
    deadline = monotonic() + 2

    def attribute(element, name):
        key = attributes.setdefault(name, None)
        if key is None:
            key = cf.CFStringCreateWithCString(None, name.encode(), 0x08000100)
            attributes[name] = key
        value = C.c_void_p()
        if ax.AXUIElementCopyAttributeValue(element, key, C.byref(value)) == 0:
            return value.value
        return None

    def string(element, name):
        value = attribute(element, name)
        if not value:
            return ''
        try:
            text = value
            if cf.CFGetTypeID(value) == cf.CFURLGetTypeID():
                text = cf.CFURLGetString(value)
            if cf.CFGetTypeID(text) != cf.CFStringGetTypeID():
                return ''
            buffer = C.create_string_buffer(4096)
            cf.CFStringGetCString(text, buffer, len(buffer), 0x08000100)
            return buffer.value.decode('utf-8', errors='replace')
        finally:
            cf.CFRelease(value)

    def walk():
        nonlocal visited
        while pending and visited < 3000 and monotonic() < deadline:
            element = pending.pop()
            visited += 1
            yield element

    try:
        focused_window = attribute(application, 'AXFocusedWindow')
        if not focused_window:
            return 'Escape sent; no accessible foreground window'
        pending.append((cf.CFRetain(focused_window), False))
        # The document boundary prevents activating a Stop control on another site.
        for element, inside_chat in walk():
            try:
                role = string(element, 'AXRole')
                url = (string(element, 'AXURL') or string(element, 'AXDocument')) if role == 'AXWebArea' else ''
                if role == 'AXWebArea':
                    inside_chat = urlparse(url).hostname in ('chatgpt.com', 'chat.openai.com')
                    if not inside_chat:
                        continue
                if inside_chat and role == 'AXButton':
                    label = string(element, 'AXTitle') or string(element, 'AXDescription')
                    if label in ('Stop generating', 'Stop streaming', 'Stop response', 'Stop'):
                        if applications.capture_window() != pid:
                            return 'Chat cancellation skipped because focus changed'
                        current_window = attribute(application, 'AXFocusedWindow')
                        if not current_window:
                            return 'Chat cancellation skipped because focus changed'
                        try:
                            if not cf.CFEqual(current_window, focused_window):
                                return 'Chat cancellation skipped because focus changed'
                        finally:
                            cf.CFRelease(current_window)
                        action = cf.CFStringCreateWithCString(None, b'AXPress', 0x08000100)
                        try:
                            if ax.AXUIElementPerformAction(element, action) == 0:
                                return 'ChatGPT Stop button activated'
                        finally:
                            cf.CFRelease(action)
                children = attribute(element, 'AXChildren')
                if children:
                    try:
                        for index in reversed(range(cf.CFArrayGetCount(children))):
                            child = cf.CFArrayGetValueAtIndex(children, index)
                            pending.append((cf.CFRetain(child), inside_chat))
                    finally:
                        cf.CFRelease(children)
            finally:
                cf.CFRelease(element)
        return 'Escape sent; no accessible ChatGPT Stop button found'
    finally:
        for element, _ in pending:
            cf.CFRelease(element)
        for value in attributes.values():
            cf.CFRelease(value)
        if focused_window:
            cf.CFRelease(focused_window)
        cf.CFRelease(application)


if __name__ == '__main__':
    if sys.platform == 'darwin' and len(sys.argv) == 3 and sys.argv[1] == '--mac-worker':
        print(mac_worker(int(sys.argv[2])))
