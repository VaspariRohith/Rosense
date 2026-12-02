"""Windows SendInput adapter. No drivers or persistent remapping."""
import ctypes as C
from ctypes import wintypes as W
from rosense.core.keycodes import WINDOWS_KEYS, WINDOWS_EXTENDED
from rosense.platform.windows.access import WindowsIntegrity
ULONG_PTR=C.c_size_t
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000
class MOUSEINPUT(C.Structure):
    _fields_=[('dx',W.LONG),('dy',W.LONG),('mouseData',W.DWORD),('dwFlags',W.DWORD),('time',W.DWORD),('dwExtraInfo',ULONG_PTR)]
class KEYBDINPUT(C.Structure):
    _fields_=[('wVk',W.WORD),('wScan',W.WORD),('dwFlags',W.DWORD),('time',W.DWORD),('dwExtraInfo',ULONG_PTR)]
class HARDWAREINPUT(C.Structure):
    _fields_=[('uMsg',W.DWORD),('wParamL',W.WORD),('wParamH',W.WORD)]
class UNION(C.Union):
    _fields_=[('mi',MOUSEINPUT),('ki',KEYBDINPUT),('hi',HARDWAREINPUT)]
class INPUT(C.Structure):
    _anonymous_=('u',)
    _fields_=[('type',W.DWORD),('u',UNION)]

class WindowsInput:
    keys = WINDOWS_KEYS
    def __init__(self):
        user32 = C.WinDLL('user32', use_last_error=True)
        self.fn=user32.SendInput
        self.fn.argtypes=[W.UINT,C.POINTER(INPUT),C.c_int];self.fn.restype=W.UINT
        self.key_state = user32.GetAsyncKeyState
        self.key_state.argtypes = [C.c_int]
        self.key_state.restype = C.c_short
        self.clipboard_sequence = user32.GetClipboardSequenceNumber
        self.clipboard_sequence.argtypes = []
        self.clipboard_sequence.restype = W.DWORD
        self.integrity = WindowsIntegrity()
        self.click_pending = False
        for attribute, name, args, result in (
            ('pointer', 'GetPhysicalCursorPos', [C.POINTER(W.POINT)], W.BOOL),
            ('set_pointer', 'SetPhysicalCursorPos', [C.c_int, C.c_int], W.BOOL),
            ('point_window', 'WindowFromPhysicalPoint', [W.POINT], W.HWND),
            ('ancestor', 'GetAncestor', [W.HWND, W.UINT], W.HWND),
        ):
            function = getattr(user32, name)
            function.argtypes, function.restype = args, result
            setattr(self, attribute, function)
    def foreground_allowed(self):
        return self.integrity.foreground_allowed()
    def modifiers_clear(self):
        # Check both sides before taking any ownership of the shortcut.
        modifiers = (0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C)
        return not any(self.key_state(key) & 0x8000 for key in modifiers)
    def watch_screenshot(self):
        """Observe native completion/cancellation without reading clipboard content.

        This never launches a process, opens a window, or injects input. A zero
        sequence number means unavailable; the engine's timeout still applies.
        """
        before = self.clipboard_sequence()
        escape = bool(self.key_state(0x1B) & 0x8000)

        def changed():
            nonlocal escape
            current_escape = bool(self.key_state(0x1B) & 0x8000)
            pressed = current_escape and not escape
            escape = current_escape
            after = self.clipboard_sequence()
            if pressed:
                return 'escape'
            if before and after and after != before:
                return 'clipboard_changed'
            return None

        return changed
    def send(self, item):
        C.set_last_error(0)
        if self.fn(1,C.byref(item),C.sizeof(INPUT))!=1:
            raise OSError(C.get_last_error(), 'SendInput failed (possibly an elevated foreground app)')
    def mouse(self,flags,x=0,y=0,data=0):
        item=INPUT();item.type=0;item.mi=MOUSEINPUT(x,y,data&0xffffffff,flags,0,0);self.send(item)
    def type_text(self, text, guard=lambda: None):
        # Unicode events preserve the clipboard, including screenshot images.
        data = text.encode('utf-16-le')
        for offset in range(0, len(data), 2):
            guard()
            unit = int.from_bytes(data[offset:offset+2], 'little')
            item = INPUT(); item.type = 1
            item.ki = KEYBDINPUT(0, unit, 4, 0, 0)
            try:
                self.send(item)
            finally:
                item.ki.dwFlags = 6
                self.send(item)
    def release_click(self):
        if getattr(self, 'click_pending', False):
            self('mouse', 'LEFT', False)
            self.click_pending = False

    def click_at(self, x, y, expected_window, guard=lambda: None):
        """Click a live physical-coordinate label; never a covered/outside window."""
        self.release_click()
        guard()
        if self.key_state(1) & 0x8000 or self.key_state(2) & 0x8000:
            raise OSError('Release the physical mouse buttons before this command.')
        original, target = W.POINT(), W.POINT(x, y)
        if not self.pointer(C.byref(original)):
            raise OSError('Could not read the cursor position.')
        def check():
            guard()
            hwnd = self.point_window(target)
            if not hwnd or self.ancestor(hwnd, 2) != expected_window:
                raise OSError('Another window covers the Surfshark location label.')
        check()
        if not self.set_pointer(x, y):
            raise OSError('Could not reach the Surfshark location label.')
        attempted = False
        try:
            check()
            current = W.POINT()
            if not self.pointer(C.byref(current)) or (current.x, current.y) != (x, y):
                raise OSError('The pointer moved before the Surfshark location click.')
            # Send down/up together so other input cannot interleave the pair.
            events = (INPUT * 2)()
            events[0].mi.dwFlags, events[1].mi.dwFlags = 2, 4
            self.click_pending = True
            try:
                attempted = True
                if self.fn(2, events, C.sizeof(INPUT)) != 2:
                    raise OSError('The location click was not fully accepted.')
                self.click_pending = False
            finally:
                self.release_click()
        finally:
            current = W.POINT()
            # Leave the pointer at a clicked label, as a normal click would.
            # Restoring it immediately could race queued mouse-button input.
            # Restore a cancelled move only if the user has not moved it.
            if not attempted and self.pointer(C.byref(current)) and (current.x, current.y) == (x, y):
                self.set_pointer(original.x, original.y)
    def __call__(self,kind,a,b):
        if kind=='key':
            item=INPUT();item.type=1;item.ki=KEYBDINPUT(self.keys[a],0,(1 if a in WINDOWS_EXTENDED else 0)|(0 if b else 2),0,0);self.send(item)
        elif kind=='mouse':self.mouse({('LEFT',True):2,('LEFT',False):4,('RIGHT',True):8,('RIGHT',False):16}[a,b])
        elif kind=='move':self.mouse(1,a,b)
        elif kind=='scroll':
            if a:self.mouse(MOUSEEVENTF_HWHEEL,data=a)
            if b:self.mouse(MOUSEEVENTF_WHEEL,data=b)
