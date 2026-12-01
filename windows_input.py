"""Windows SendInput adapter. No drivers or persistent remapping."""
import ctypes as C
from ctypes import wintypes as W
from keycodes import WINDOWS_KEYS, WINDOWS_EXTENDED
from windows_access import WindowsIntegrity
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
    def __call__(self,kind,a,b):
        if kind=='key':
            item=INPUT();item.type=1;item.ki=KEYBDINPUT(self.keys[a],0,(1 if a in WINDOWS_EXTENDED else 0)|(0 if b else 2),0,0);self.send(item)
        elif kind=='mouse':self.mouse({('LEFT',True):2,('LEFT',False):4,('RIGHT',True):8,('RIGHT',False):16}[a,b])
        elif kind=='move':self.mouse(1,a,b)
        elif kind=='scroll':
            if a:self.mouse(MOUSEEVENTF_HWHEEL,data=a)
            if b:self.mouse(MOUSEEVENTF_WHEEL,data=b)
