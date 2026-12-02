"""Regressions from touchpad/screenshot lockout reports; no desktop input."""
import unittest
from unittest.mock import Mock

from rosense.core.engine import Engine, Frame
from rosense.platform.windows.input import WindowsInput


class TestInputRecovery(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.apps = []
        self.engine = Engine(lambda *event: self.events.append(event), activate=self.apps.append)
        self.step(0)

    def step(self, now, **values):
        self.engine.step(Frame(**values), now)

    def open_capture(self):
        self.step(.1, r3=True)
        self.step(.2)
        self.step(1)

    def test_four_physical_clicks_after_capture_do_not_lock_out_enter_or_copy(self):
        self.open_capture()
        for now in (1.1, 1.3, 1.5, 1.7):
            self.step(now, click=True)
            self.step(now+.05)
        self.step(2, cross=True)
        self.step(2.1)
        self.step(2.2, square=True)
        self.assertEqual([e for e in self.events if e[0] == 'mouse'],
                         [('mouse', 'LEFT', True), ('mouse', 'LEFT', False)] * 4)
        self.assertIn(('key', 'ENTER', True), self.events)
        self.assertIn(('key', 'C', True), self.events)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertIsNone(self.engine.held_mouse)

    def test_touchpad_drag_can_complete_a_screenshot(self):
        self.open_capture()
        self.step(1.1, click=True, fingers=((0, .2, .2),))
        self.step(1.2, click=True, fingers=((0, .5, .5),))
        self.step(1.3, fingers=((0, .5, .5),))
        self.step(1.4)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertEqual([e for e in self.events if e[0] == 'mouse'],
                         [('mouse', 'LEFT', True), ('mouse', 'LEFT', False)])

    def test_capture_has_a_bounded_wait(self):
        self.open_capture()
        self.step(40)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.step(40.1)
        self.step(40.2, cross=True)
        self.assertIn(('key', 'ENTER', True), self.events)
        self.assertFalse(self.engine.held_keys)

    def test_browser_button_can_exit_an_abandoned_capture(self):
        self.open_capture()
        self.step(1.1, up=True)
        self.assertEqual(self.apps, ['browser'])
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertIn(('key', 'ESC', True), self.events)

    def test_r3_can_release_its_drag_while_a_physical_modifier_is_down(self):
        self.open_capture()
        self.step(1.1, r3=True)
        self.step(1.2)
        self.engine.modifiers_clear = lambda: False
        self.step(1.3, r3=True)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertIsNone(self.engine.held_mouse)

    def test_touchpad_press_during_opening_is_forwarded(self):
        self.step(.1, r3=True)
        self.step(.2, click=True)
        self.step(.3)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertEqual(self.events[-2:], [('mouse', 'LEFT', True), ('mouse', 'LEFT', False)])

    def test_external_clipboard_completion_restores_controls(self):
        signal = Mock(return_value=None)
        self.engine.watch_screenshot = lambda: signal
        self.open_capture()
        signal.return_value = 'clipboard_changed'
        self.step(1.1)
        self.step(1.2, cross=True)
        self.assertEqual(self.engine.mode, 'IDLE')
        self.assertIn(('key', 'ENTER', True), self.events)
        self.assertIsNone(self.engine.snip_watch)

    def test_command_on_same_frame_as_native_completion_is_not_lost(self):
        signal = Mock(return_value=None)
        self.engine.watch_screenshot = lambda: signal
        self.open_capture()
        signal.return_value = 'clipboard_changed'
        self.step(1.1, up=True)
        self.assertEqual(self.apps, ['browser'])

    def test_switching_apps_releases_a_held_touchpad_click(self):
        self.step(.1, click=True)
        self.step(.2, click=True, create=True)
        self.step(.3)
        self.assertIsNone(self.engine.held_mouse)
        self.assertFalse(self.engine.held_keys)
        self.assertEqual([e for e in self.events if e[0] == 'mouse'],
                         [('mouse', 'LEFT', True), ('mouse', 'LEFT', False)])

    def test_physical_escape_does_not_inject_an_extra_escape(self):
        self.engine.watch_screenshot = lambda: (lambda: 'escape')
        self.step(.1, r3=True)
        before = list(self.events)
        self.step(.2)
        self.assertEqual(self.events, before)
        self.assertEqual(self.engine.mode, 'IDLE')

    def test_timeout_cancels_before_releasing_a_drag(self):
        self.open_capture()
        self.step(1.1, r3=True)
        self.step(40)
        self.assertEqual(self.events[-3:], [('key', 'ESC', True), ('key', 'ESC', False),
                                           ('mouse', 'LEFT', False)])
        self.assertIsNone(self.engine.held_mouse)
        self.assertFalse(self.engine.held_keys)

    def test_native_completion_cannot_leak_a_tap_on_finger_lift(self):
        signal = Mock(return_value=None)
        self.engine.watch_screenshot = lambda: signal
        self.open_capture()
        self.step(1.1, fingers=((0, .3, .3),))
        signal.return_value = 'clipboard_changed'
        self.step(1.15, fingers=((0, .3, .3),))
        self.step(1.2)
        self.assertFalse(any(e[0] == 'mouse' for e in self.events))

    def test_l2_and_r2_escape_abandoned_capture_before_activating(self):
        for trigger, expected in (('l2', set()), ('r2', {'CTRL', 'WIN'}), ('create', {'ALT'})):
            with self.subTest(trigger=trigger):
                self.engine.cleanup()
                self.step(0)
                self.open_capture()
                self.step(1.1, **{trigger: True if trigger == 'create' else .8})
                self.assertEqual(self.engine.held_keys, expected)
                self.engine.cleanup()
                self.assertFalse(self.engine.held_keys)

    def test_release_failure_stays_owned_for_cleanup_retry(self):
        self.open_capture()
        self.step(1.1, click=True)
        original_emit = self.engine.emit
        def fail(kind, value, down):
            if kind == 'mouse' and not down:
                raise OSError('mouse release rejected')
            original_emit(kind, value, down)
        self.engine.emit = fail
        with self.assertRaises(OSError):
            self.step(1.2)
        self.assertEqual(self.engine.mouse_owner, 'touchpad')
        self.engine.emit = original_emit
        self.engine.cleanup()
        self.assertIsNone(self.engine.held_mouse)
        self.assertIsNone(self.engine.mouse_owner)


class TestScreenshotSignals(unittest.TestCase):
    def setUp(self):
        self.output = WindowsInput.__new__(WindowsInput)
        self.output.clipboard_sequence = Mock(return_value=10)
        self.output.key_state = Mock(return_value=0)

    def test_clipboard_sequence_only_no_contents_or_input(self):
        watch = self.output.watch_screenshot()
        self.assertIsNone(watch())
        self.output.clipboard_sequence.return_value = 11
        self.assertEqual(watch(), 'clipboard_changed')

    def test_unavailable_clipboard_does_not_falsely_complete(self):
        self.output.clipboard_sequence.return_value = 0
        watch = self.output.watch_screenshot()
        self.output.clipboard_sequence.return_value = 11
        self.assertIsNone(watch())

    def test_escape_is_an_edge_not_a_preheld_key(self):
        self.output.key_state.return_value = 0x8000
        watch = self.output.watch_screenshot()
        self.assertIsNone(watch())
        self.output.key_state.return_value = 0
        self.assertIsNone(watch())
        self.output.key_state.return_value = 0x8000
        self.assertEqual(watch(), 'escape')


if __name__ == '__main__':
    unittest.main()
