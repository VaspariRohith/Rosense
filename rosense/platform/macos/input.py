"""macOS keyboard and mouse output through public CoreGraphics APIs."""
import ctypes as C
from math import hypot
from time import monotonic
from rosense.core.keycodes import MAC_KEYS


class Point(C.Structure):
    _fields_ = [('x', C.c_double), ('y', C.c_double)]


class MacInput:
    keys = MAC_KEYS
    modifier_flags = {'CTRL': 1 << 18, 'ALT': 1 << 19, 'SHIFT': 1 << 17,
                      'CMD': 1 << 20, 'FN': 1 << 23}

    def __init__(self):
        self.cg = C.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
        self.cf = C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
        self.cf.CFRelease.argtypes = [C.c_void_p]
        self.cf.CFRelease.restype = None
        signatures = {
            'CGEventCreate': (C.c_void_p, [C.c_void_p]),
            'CGEventGetLocation': (Point, [C.c_void_p]),
            'CGEventCreateKeyboardEvent': (C.c_void_p, [C.c_void_p, C.c_uint16, C.c_bool]),
            'CGEventCreateMouseEvent': (C.c_void_p, [C.c_void_p, C.c_uint32, Point, C.c_uint32]),
            'CGEventCreateScrollWheelEvent2': (C.c_void_p, [C.c_void_p, C.c_uint32,
                                                       C.c_uint32, C.c_int32, C.c_int32, C.c_int32]),
            'CGEventSetFlags': (None, [C.c_void_p, C.c_uint64]),
            'CGEventKeyboardSetUnicodeString': (None, [C.c_void_p, C.c_ulong, C.POINTER(C.c_uint16)]),
            'CGEventSetIntegerValueField': (None, [C.c_void_p, C.c_uint32, C.c_int64]),
            'CGEventPost': (None, [C.c_uint32, C.c_void_p]),
            'CGEventSourceFlagsState': (C.c_uint64, [C.c_int32]),
            'CGPreflightPostEventAccess': (C.c_bool, []),
        }
        for name, (result, arguments) in signatures.items():
            function = getattr(self.cg, name)
            function.restype, function.argtypes = result, arguments
        self.held_modifiers = set()
        self.held_mouse = None
        self.last_click = None
        self.click_count = 1
        self.scroll_remainder = [0., 0.]

    def check_access(self):
        if not self.cg.CGPreflightPostEventAccess():
            raise PermissionError(
                'Enable Accessibility access for the launching Terminal/Python in '
                'System Settings > Privacy & Security > Accessibility, then restart RoSense.')

    def modifiers_clear(self):
        mask = sum(self.modifier_flags.values())
        return not self.cg.CGEventSourceFlagsState(0) & mask

    def position(self):
        event = self.cg.CGEventCreate(None)
        if not event:
            raise OSError('Cannot read macOS cursor location')
        try:
            return self.cg.CGEventGetLocation(event)
        finally:
            self.cf.CFRelease(event)

    def post(self, event, flags=None, click_count=None):
        if not event:
            raise OSError('CoreGraphics could not create an input event')
        try:
            if flags is not None:
                self.cg.CGEventSetFlags(event, flags)
            if click_count is not None:
                self.cg.CGEventSetIntegerValueField(event, 1, click_count)
            self.cg.CGEventPost(0, event)
        finally:
            self.cf.CFRelease(event)

    def type_text(self, text, guard=lambda: None):
        for character in text:
            guard()
            encoded = character.encode('utf-16-le')
            units = (C.c_uint16 * (len(encoded)//2)).from_buffer_copy(encoded)
            for down in (True, False):
                event = self.cg.CGEventCreateKeyboardEvent(None, 0, down)
                if not event:
                    raise OSError('Could not create Unicode keyboard input')
                self.cg.CGEventKeyboardSetUnicodeString(event, len(units), units)
                self.post(event, flags=0)

    def __call__(self, kind, a, b):
        if kind == 'key':
            modifiers = self.held_modifiers.copy()
            if a in self.modifier_flags:
                if b:
                    modifiers.add(a)
                else:
                    modifiers.discard(a)
            flags = sum(self.modifier_flags[key] for key in modifiers)
            event = self.cg.CGEventCreateKeyboardEvent(None, self.keys[a], b)
            self.post(event, flags=flags)
            self.held_modifiers = modifiers
        elif kind == 'move':
            point = self.position()
            point.x += a
            point.y += b
            event_type = {'LEFT': 6, 'RIGHT': 7}.get(self.held_mouse, 5)
            self.post(self.cg.CGEventCreateMouseEvent(None, event_type, point,
                                                     int(self.held_mouse == 'RIGHT')))
        elif kind == 'mouse':
            point = self.position()
            if b:
                now = monotonic()
                if (self.last_click and self.last_click[0] == a
                        and now - self.last_click[1] <= .5
                        and hypot(point.x - self.last_click[2], point.y - self.last_click[3]) <= 4):
                    self.click_count += 1
                else:
                    self.click_count = 1
                self.last_click = (a, now, point.x, point.y)
            event_type = {('LEFT', True): 1, ('LEFT', False): 2,
                          ('RIGHT', True): 3, ('RIGHT', False): 4}[a, b]
            self.post(self.cg.CGEventCreateMouseEvent(None, event_type, point, int(a == 'RIGHT')),
                      click_count=self.click_count)
            self.held_mouse = a if b else None
        elif kind == 'scroll':
            # Convert Windows wheel units to pixels. Quartz horizontal signs are reversed.
            self.scroll_remainder[0] += -a / 4
            self.scroll_remainder[1] += b / 4
            horizontal, vertical = map(int, self.scroll_remainder)
            self.scroll_remainder[0] -= horizontal
            self.scroll_remainder[1] -= vertical
            if horizontal or vertical:
                self.post(self.cg.CGEventCreateScrollWheelEvent2(None, 0, 2, vertical, horizontal, 0))
