"""Exercise normalized SDL reports through the mapper without a real controller."""
import ctypes as C
import unittest
from unittest.mock import Mock

from rosense.core.engine import Engine
from rosense.controller.sdl import SDL


class TestSDLMapping(unittest.TestCase):
    def setUp(self):
        self.buttons = set()
        self.axes = {}
        self.backend = SDL.__new__(SDL)
        self.backend.pad = 123
        self.backend.pad_ready_at = 0
        for name in ('SDL_PumpEvents', 'SDL_UpdateGamepads', 'SDL_FlushEvents'):
            setattr(self.backend, name, Mock())
        self.backend.SDL_GamepadConnected = lambda pad: True
        self.backend.SDL_GetNumGamepadTouchpads = lambda pad: 0
        self.backend.SDL_GetGamepadButton = lambda pad, index: index in self.buttons
        self.backend.SDL_GetGamepadAxis = lambda pad, index: self.axes.get(index, 0)
        self.events, self.apps, self.windows = [], [], []
        self.engine = Engine(lambda *event: self.events.append(event), activate=self.apps.append,
                             capture_window=lambda: (123, 456),
                             control_window=lambda *action: self.windows.append(action))
        self.step(0)

    def step(self, now):
        self.engine.step(self.backend.poll(), now)

    def test_normalized_buttons_reach_the_intended_actions(self):
        # Independent expected SDL IDs from SDL 3.4.20's SDL_GamepadButton enum.
        cases = ((0, ('key', 'ENTER', True)), (1, ('key', 'BACKSPACE', True)),
                 (2, ('key', 'C', True)), (3, ('key', 'V', True)),
                 (7, ('key', 'ESC', True)), (8, ('key', 'S', True)),
                 (20, ('mouse', 'LEFT', True)))
        for index, action in cases:
            with self.subTest(button=index):
                self.engine.cleanup()
                self.buttons.clear()
                self.step(0)
                self.events.clear()
                self.buttons.add(index)
                self.step(.1)
                self.assertIn(action, self.events)
                self.buttons.clear()
                self.step(.2)
                self.engine.cleanup()
                self.assertFalse(self.engine.held_keys)
                self.assertIsNone(self.engine.held_mouse)

    def test_app_buttons_focus_existing_targets(self):
        for index in (9, 10, 11, 12, 13):
            self.buttons.add(index)
            self.step(index)
            self.buttons.clear()
            self.step(index+.1)
        self.assertEqual(self.apps, ['chatgpt', 'claude', 'browser', 'outlook', 'explorer'])

    def test_dpad_right_minimizes_and_three_presses_close(self):
        self.buttons.add(14)
        self.step(.1)
        self.buttons.clear()
        self.step(.8)
        self.assertEqual(self.windows, [('minimize', (123, 456))])
        for now in (1., 1.2, 1.4):
            self.buttons.add(14)
            self.step(now)
            self.buttons.clear()
            self.step(now+.05)
        self.assertEqual(self.windows[-1], ('close', (123, 456)))

    def test_touchpad_switch_is_not_raw_ps5_b11_or_microphone_b15(self):
        for index in (5, 6, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25):
            self.buttons.add(index)
            self.step(.1)
            self.buttons.clear()
            self.step(.2)
        self.assertEqual(self.events, [])
        self.assertEqual(self.apps, [])
        # Normalized 11 really is D-pad up; physical HID b11 is remapped by SDL.
        self.buttons.add(11)
        self.step(.3)
        self.assertEqual(self.apps, ['browser'])
        self.assertFalse(self.backend.poll().click)

    def test_trigger_reports_hold_dictation_and_cycle_all_apps(self):
        self.axes[5] = 26000
        self.step(.1)
        self.assertEqual(self.engine.held_keys, {'CTRL', 'WIN'})
        self.axes[5] = 0
        self.step(.2)
        self.assertFalse(self.engine.held_keys)
        self.buttons.add(4)
        self.step(.3)
        self.step(1)
        self.step(1.4)
        self.assertEqual(self.events.count(('key', 'TAB', True)), 3)
        self.buttons.clear()
        self.step(1.5)
        self.assertFalse(self.engine.held_keys)

    def test_sticks_have_correct_axes_and_directions(self):
        self.axes[1] = -26000
        self.step(.1)
        self.assertIn(('scroll', 0, 120), self.events)
        self.axes[1] = 0
        self.axes[2] = 26000
        self.step(.2)
        self.assertTrue(any(e[0] == 'move' and e[1] > 0 for e in self.events))

    def test_native_touch_reports_reach_right_click_and_release(self):
        self.backend.SDL_GetNumGamepadTouchpads = lambda pad: 1
        self.backend.SDL_GetNumGamepadTouchpadFingers = lambda pad, touchpad: 2
        def finger(pad, touchpad, index, down, x, y, pressure):
            C.cast(down, C.POINTER(C.c_bool))[0] = True
            C.cast(x, C.POINTER(C.c_float))[0] = .2 + index*.3
            C.cast(y, C.POINTER(C.c_float))[0] = .4
            return True
        self.backend.SDL_GetGamepadTouchpadFinger = finger
        self.buttons.add(20)
        self.step(.1)
        self.buttons.clear()
        self.step(.2)
        self.assertEqual(self.events, [('mouse', 'RIGHT', True), ('mouse', 'RIGHT', False)])


if __name__ == '__main__':
    unittest.main()
