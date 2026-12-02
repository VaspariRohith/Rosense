import ctypes
import unittest
from unittest.mock import Mock
from rosense.core.engine import Engine, Frame
from rosense.platform.windows.apps import Applications
from rosense.platform.macos.apps import MacApplications


class TestWindowGestures(unittest.TestCase):
    def setUp(self):
        self.actions = []
        self.engine = Engine(lambda *event: None, capture_window=lambda: (123, 456),
                             control_window=lambda *action: self.actions.append(action))
        self.step(0)

    def step(self, now, **values):
        self.engine.step(Frame(**values), now)

    def test_single_press_minimizes_once_after_the_recognition_window(self):
        self.step(.1, right=True)
        self.step(.2)
        self.step(.69)
        self.assertEqual(self.actions, [])
        self.step(.71)
        self.step(1)
        self.assertEqual(self.actions, [('minimize', (123, 456))])

    def test_three_presses_close_original_target_without_minimizing(self):
        for now, down in ((.1, True), (.2, False), (.3, True), (.4, False), (.5, True)):
            self.step(now, right=down)
        self.step(1)
        self.assertEqual(self.actions, [('close', (123, 456))])

    def test_hold_is_one_press_and_two_presses_minimize_once(self):
        self.step(.1, right=True)
        self.step(.2, right=True)
        self.step(.3)
        self.step(.4, right=True)
        self.step(.71, right=True)
        self.assertEqual(self.actions, [('minimize', (123, 456))])

    def test_disconnect_discards_a_pending_window_action(self):
        self.step(.1, right=True)
        self.engine.cleanup()
        self.step(.8)
        self.step(1)
        self.assertEqual(self.actions, [])

    def test_dictation_discards_a_pending_window_action(self):
        self.step(.1, right=True)
        self.step(.2, r2=.8)
        self.step(.9, r2=.8)
        self.step(1)
        self.assertEqual(self.actions, [])

    def test_screenshot_and_cancel_discard_a_pending_window_action(self):
        self.step(.1, right=True)
        self.step(.2, r3=True)
        self.step(.3, l3=True)
        self.step(.35)
        self.step(.4, l3=True)
        self.step(1)
        self.assertEqual(self.actions, [])

    def test_three_presses_must_fit_within_total_time_window(self):
        for now, down in ((.1, True), (.2, False), (.45, True), (.5, False), (.8, True)):
            self.step(now, right=down)
        self.assertFalse(any(action[0] == 'close' for action in self.actions))


class TestNativeWindowActions(unittest.TestCase):
    def setUp(self):
        self.apps = Applications.__new__(Applications)
        self.apps.user32 = Mock()
        self.apps.user32.IsWindow.return_value = True
        self.apps.capture_window = Mock(return_value=(123, 456))
        self.apps.notice = ''

    def test_focus_change_cancels_close(self):
        self.apps.capture_window.return_value = (456, 789)
        self.apps.control_window('close', (123, 456))
        self.apps.user32.PostMessageW.assert_not_called()

    def test_close_is_normal_window_close(self):
        self.apps.control_window('close', (123, 456))
        self.apps.user32.PostMessageW.assert_called_once_with(123, 0x0010, 0, 0)

    def test_minimize_uses_original_window(self):
        self.apps.control_window('minimize', (123, 456))
        self.apps.user32.ShowWindowAsync.assert_called_once_with(123, 6)

    def test_mac_shortcuts_use_command_m_and_command_q(self):
        apps = MacApplications.__new__(MacApplications)
        apps.capture_window = Mock(return_value=456)
        shortcut = Mock()
        apps.control_window('minimize', 456, shortcut)
        apps.control_window('close', 456, shortcut)
        self.assertEqual([call.args[0] for call in shortcut.call_args_list],
                         [('CMD','M'), ('CMD','Q')])
