"""Small ctypes adapter around official SDL3 gamepad APIs."""
from rosense.paths import PROJECT_ROOT

import ctypes as C
import sys
from pathlib import Path
from time import monotonic
from rosense.core.engine import Frame

SDL_INIT_GAMEPAD = 0x00002000
SDL_GAMEPAD_TYPE_PS5 = 6
SDL_GAMEPAD_AXIS_LEFTX = 0
SDL_GAMEPAD_AXIS_LEFTY = 1
SDL_GAMEPAD_AXIS_RIGHT_TRIGGER = 5
SDL_GAMEPAD_BUTTON_SOUTH = 0
SDL_GAMEPAD_BUTTON_EAST = 1
SDL_GAMEPAD_BUTTON_LEFT_STICK = 7
SDL_GAMEPAD_BUTTON_RIGHT_STICK = 8
SDL_GAMEPAD_BUTTON_TOUCHPAD = 20
SDL_GAMEPAD_BUTTON_BACK = 4  # DualSense Create; GUIDE (5) remains unassigned.
# Normalized SDL3 gamepad IDs, not the device's raw HID button numbers.
# In the PS5 HID mapping raw b11 becomes normalized TOUCHPAD (20), not D-pad up.
BUTTONS = {'cross': SDL_GAMEPAD_BUTTON_SOUTH, 'circle': SDL_GAMEPAD_BUTTON_EAST,
           'square': 2, 'triangle': 3, 'l3': SDL_GAMEPAD_BUTTON_LEFT_STICK,
           'r3': SDL_GAMEPAD_BUTTON_RIGHT_STICK, 'l1': 9, 'r1': 10,
           'up': 11, 'down': 12, 'left': 13, 'right': 14,
           'click': SDL_GAMEPAD_BUTTON_TOUCHPAD, 'create': SDL_GAMEPAD_BUTTON_BACK}
SDL_JOYSTICK_CONNECTION_WIRED = 1
SDL_JOYSTICK_CONNECTION_WIRELESS = 2
SDL_VERSION = 3_004_020
SONY_VENDOR = 0x054C
DUALSENSE_EDGE_PRODUCT = 0x0DF2


def controller_model(vendor, product, name=''):
    """Identify hardware model, never infer the physical finish from an ID."""
    if vendor == SONY_VENDOR and product == DUALSENSE_EDGE_PRODUCT:
        return 'edge'
    if vendor in (0, SONY_VENDOR) and product == 0 and 'dualsense edge' in name.casefold():
        return 'edge'
    return 'dualsense'

class SDL:
    def __init__(self):
        directory = PROJECT_ROOT
        library = directory / ('SDL3.framework/SDL3' if sys.platform == 'darwin' else 'SDL3.dll')
        self.dll=C.CDLL(str(library))
        self.pad=None
        self.model = None
        self.pad_ready_at = 0
        self.initialized = False
        self.bind('SDL_GetVersion', C.c_int)
        if self.SDL_GetVersion() != SDL_VERSION:
            raise RuntimeError('Expected SDL 3.4.20. Run Setup.bat to check the runtime.')
        self.bind('SDL_SetHint',C.c_bool,C.c_char_p,C.c_char_p)
        self.bind('SDL_Init',C.c_bool,C.c_uint32)
        self.bind('SDL_Quit',None)
        self.bind('SDL_GetError',C.c_char_p)
        self.bind('SDL_GetGamepads',C.POINTER(C.c_uint32),C.POINTER(C.c_int))
        self.bind('SDL_free',None,C.c_void_p)
        self.bind('SDL_GetRealGamepadTypeForID',C.c_int,C.c_uint32)
        self.bind('SDL_OpenGamepad',C.c_void_p,C.c_uint32)
        self.bind('SDL_CloseGamepad',None,C.c_void_p)
        self.bind('SDL_GamepadConnected',C.c_bool,C.c_void_p)
        self.bind('SDL_GetGamepadName',C.c_char_p,C.c_void_p)
        self.bind('SDL_GetGamepadVendor', C.c_uint16, C.c_void_p)
        self.bind('SDL_GetGamepadProduct', C.c_uint16, C.c_void_p)
        self.bind('SDL_GetGamepadButton',C.c_bool,C.c_void_p,C.c_int)
        self.bind('SDL_GetGamepadAxis',C.c_int16,C.c_void_p,C.c_int)
        self.bind('SDL_GetNumGamepadTouchpads',C.c_int,C.c_void_p)
        self.bind('SDL_GetNumGamepadTouchpadFingers',C.c_int,C.c_void_p,C.c_int)
        self.bind('SDL_GetGamepadTouchpadFinger',C.c_bool,C.c_void_p,C.c_int,C.c_int,C.POINTER(C.c_bool),C.POINTER(C.c_float),C.POINTER(C.c_float),C.POINTER(C.c_float))
        self.bind('SDL_PumpEvents',None)
        self.bind('SDL_UpdateGamepads',None)
        self.bind('SDL_SetGamepadEventsEnabled', None, C.c_bool)
        self.bind('SDL_SetJoystickEventsEnabled', None, C.c_bool)
        self.bind('SDL_FlushEvents', None, C.c_uint32, C.c_uint32)
        self.bind('SDL_GetGamepadConnectionState',C.c_int,C.c_void_p)
        for k,v in [('SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS','1'),('SDL_JOYSTICK_HIDAPI_PS5','1'),('SDL_JOYSTICK_ENHANCED_REPORTS','1')]:
            if not self.SDL_SetHint(k.encode(),v.encode()):
                raise RuntimeError(f'Cannot set required SDL hint {k}')
        # SDL_Quit is safe even when initialization fails partway through.
        self.initialized = True
        try:
            if not self.SDL_Init(SDL_INIT_GAMEPAD):
                raise RuntimeError(self.SDL_GetError().decode(errors='replace'))
            self.SDL_SetGamepadEventsEnabled(False)
            self.SDL_SetJoystickEventsEnabled(False)
        except Exception:
            self.close()
            raise
    def bind(self,name,restype,*args):
        f=getattr(self.dll,name);f.restype=restype;f.argtypes=list(args);setattr(self,name,f)
    def poll(self):
        self.SDL_PumpEvents(); self.SDL_UpdateGamepads()
        # This backend reads snapshots and does not consume SDL_Event payloads.
        self.SDL_FlushEvents(0, 0xFFFF)
        if self.pad and not self.SDL_GamepadConnected(self.pad):
            self.close_pad(); return None
        if not self.pad:
            n=C.c_int(); ids=self.SDL_GetGamepads(C.byref(n))
            try:
                if ids:
                    for i in range(n.value):
                        if self.SDL_GetRealGamepadTypeForID(ids[i]) == SDL_GAMEPAD_TYPE_PS5:
                            self.pad=self.SDL_OpenGamepad(ids[i])
                            if self.pad:
                                name = (self.SDL_GetGamepadName(self.pad) or b'').decode(errors='replace')
                                self.model = controller_model(self.SDL_GetGamepadVendor(self.pad),
                                                              self.SDL_GetGamepadProduct(self.pad), name)
                                # Give Bluetooth time to deliver its first full input report.
                                self.pad_ready_at = monotonic() + .15
                                break
            finally:
                if ids:self.SDL_free(ids)
        if not self.pad or monotonic() < self.pad_ready_at:
            return None
        p=self.pad; button=lambda i:self.SDL_GetGamepadButton(p,i)
        fingers=[]
        if self.SDL_GetNumGamepadTouchpads(p)>0:
            for i in range(min(2,self.SDL_GetNumGamepadTouchpadFingers(p,0))):
                down=C.c_bool();x=C.c_float();y=C.c_float()
                if self.SDL_GetGamepadTouchpadFinger(p,0,i,C.byref(down),C.byref(x),C.byref(y),None) and down.value:fingers.append((i,x.value,y.value))
        return Frame(
            r2=max(0, self.SDL_GetGamepadAxis(p, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER)) / 32767,
            left_y=self.SDL_GetGamepadAxis(p, SDL_GAMEPAD_AXIS_LEFTY) / 32768,
            left_x=self.SDL_GetGamepadAxis(p, SDL_GAMEPAD_AXIS_LEFTX) / 32768,
            right_x=self.SDL_GetGamepadAxis(p, 2) / 32768,
            right_y=self.SDL_GetGamepadAxis(p, 3) / 32768,
            l2=max(0, self.SDL_GetGamepadAxis(p, 4)) / 32767,
            **{name: button(index) for name, index in BUTTONS.items()},
            fingers=tuple(fingers),
        )
    def status(self):
        if not self.pad:return 'Waiting for DualSense'
        state=self.SDL_GetGamepadConnectionState(self.pad)
        transport = {SDL_JOYSTICK_CONNECTION_WIRED: 'wired',
                     SDL_JOYSTICK_CONNECTION_WIRELESS: 'wireless'}.get(state, 'connection unknown')
        name = (self.SDL_GetGamepadName(self.pad) or b'DualSense').decode(errors='replace')
        return f'{name} | {transport} | touchpads: {self.SDL_GetNumGamepadTouchpads(self.pad)}'
    def close_pad(self):
        pad, self.pad = self.pad, None
        self.model = None
        if pad:
            self.SDL_CloseGamepad(pad)
    def close(self):
        if not self.initialized:
            return
        self.initialized = False
        try:
            self.close_pad()
        finally:
            self.SDL_Quit()
