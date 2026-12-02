"""Fast repeat commands without replaying held controls or skipping voice guards."""
from queue import Queue
import threading
import unittest
from unittest.mock import Mock, patch

from rosense.commands.actions import DesktopActions
from rosense.commands.helper import CommandWindow
from rosense.commands.mode import CommandMode
from rosense.commands.parser import Application
from rosense.commands.protocol import Capture
from rosense.core.engine import Engine, Frame


class TestCommandResponsiveness(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(lambda *event: self.events.append(event))
        self.mode = CommandMode(self.engine, Mock())
        self.engine.command_action = self.mode.request
        self.mode.launch = Mock()
        self.mode.peer = Mock()
        self.mode.authenticated = True
        self.mode.session = self.mode.serial = 1
        self.mode.phase = 'executing'
        self.engine.mode = 'COMMAND'

    def finish_with(self, frame):
        self.engine.prev = frame
        self.mode.handle({'event': 'done', 'session': 1, 'message': 'Done'})

    def double_l2(self, **held):
        self.engine.step(Frame(l2=.8, **held), 10)
        self.engine.step(Frame(**held), 10.05)
        self.engine.step(Frame(l2=.8, **held), 10.12)

    def test_next_command_accepts_fresh_l2_with_finger_resting_and_stick_tilted(self):
        held = {'fingers': ((0, .2, .3),), 'left_x': .8,
                'cross': True, 'create': True, 'r3': True, 'click': True}
        self.finish_with(Frame(**held))
        self.assertTrue(self.engine.command_rearm)
        self.double_l2(**held)
        self.assertEqual(self.mode.session, 2)
        self.assertEqual(self.mode.phase, 'preparing')
        self.mode.launch.assert_called_once()
        self.assertEqual(self.events, [])

    def test_held_buttons_clicks_and_motion_are_not_replayed_into_new_target(self):
        frame = Frame(cross=True, click=True, right=True, left_x=.9,
                      right_x=.9, fingers=((0, .2, .3),))
        self.finish_with(frame)
        self.engine.step(frame, 10)
        self.engine.step(frame, 11)
        self.assertFalse(self.engine.armed)
        self.assertEqual(self.events, [])

    def test_held_r2_still_blocks_command_activation(self):
        self.finish_with(Frame(r2=.9))
        self.double_l2(r2=.9)
        self.mode.launch.assert_not_called()
        self.assertEqual(self.events, [])

    def test_preheld_l2_must_release_then_make_two_fresh_taps(self):
        held = {'fingers': ((0, .2, .3),)}
        self.finish_with(Frame(l2=.8, **held))
        self.engine.step(Frame(l2=.8, **held), 10)
        self.engine.step(Frame(**held), 10.02)
        self.engine.step(Frame(l2=.8, **held), 10.05)
        self.mode.launch.assert_not_called()
        self.engine.step(Frame(**held), 10.09)
        self.engine.step(Frame(l2=.8, **held), 10.15)
        self.mode.launch.assert_called_once()

    def test_disconnect_cleanup_removes_command_only_rearming(self):
        self.finish_with(Frame(fingers=((0, .2, .3),)))
        self.engine.cleanup()
        self.assertFalse(self.engine.command_rearm)
        self.double_l2(fingers=((0, .2, .3),))
        self.mode.launch.assert_not_called()

    def test_normal_neutral_release_restores_navigation(self):
        self.finish_with(Frame(fingers=((0, .2, .3),)))
        self.engine.step(Frame(), 10)
        self.assertTrue(self.engine.armed)
        self.assertFalse(self.engine.command_rearm)
        self.engine.step(Frame(cross=True), 10.1)
        self.assertEqual(self.events, [('key', 'ENTER', True), ('key', 'ENTER', False)])

    def test_l3_cancels_command_only_rearming(self):
        self.finish_with(Frame(fingers=((0, .2, .3),)))
        self.engine.step(Frame(l3=True, fingers=((0, .2, .3),)), 10)
        self.assertFalse(self.engine.command_rearm)

    def test_helper_close_does_not_leave_fast_rearming_enabled(self):
        self.finish_with(Frame(fingers=((0, .2, .3),)))
        self.mode.close()
        self.assertFalse(self.engine.command_rearm)

    def test_explicit_typed_request_is_available_in_command_ready_state(self):
        self.finish_with(Frame(fingers=((0, .2, .3),)))
        with patch.object(self.mode, 'helper_foreground', return_value=True):
            self.mode.handle({'event': 'typed_requested', 'command': 'Open Notepad'})
        self.assertEqual(self.mode.phase, 'executing')
        self.assertEqual(self.mode.session, 2)

    def test_initial_connection_still_requires_all_controls_neutral(self):
        self.engine.reset()
        self.mode.session = None
        self.double_l2(fingers=((0, .2, .3),))
        self.mode.launch.assert_not_called()
        self.assertFalse(self.engine.armed)

    def test_transcript_settles_faster_but_every_text_change_restarts_the_wait(self):
        capture = Capture()
        capture.begin(1, 0)
        capture.phase = 'listening'
        capture.update('Open Notepad', .5)
        capture.finish(1)
        self.assertFalse(capture.ready(1.49))
        self.assertTrue(capture.ready(1.51))
        capture.update('Open Notepad in a new window', 1.6)
        self.assertFalse(capture.ready(1.9))
        self.assertTrue(capture.ready(2.11))

    def test_verified_warm_app_focus_finishes_within_a_quarter_second(self):
        desktop = DesktopActions.__new__(DesktopActions)
        desktop.cancelled = threading.Event()
        desktop.find = Mock(return_value=(1, 2))
        desktop.focus_window = Mock()
        desktop.windows = Mock()
        desktop.windows.capture_window.return_value = (1, 2)
        desktop.matches = Mock(return_value=True)
        clock = [0.]
        desktop.wait = lambda seconds: clock.__setitem__(0, clock[0]+seconds)
        with patch('rosense.commands.actions.monotonic', side_effect=lambda: clock[0]):
            self.assertEqual(desktop.activate(Application('Notepad', 'notepad.exe')), (1, 2))
        self.assertLessEqual(clock[0], .25)

    def test_success_card_clears_quickly_without_hiding_a_new_session(self):
        panel = CommandWindow.__new__(CommandWindow)
        panel.capture = Capture()
        panel.capture.begin(4, 0)
        for name in ('root', 'text', 'peer', 'status', 'desktop', 'finish_button',
                     'run_button', 'settings_button'):
            setattr(panel, name, Mock())
        panel.worker = panel.pending_begin = panel.worker_deadline = None
        panel.quarantine_until = None
        panel.show = Mock()
        with patch('rosense.commands.helper.monotonic', return_value=10):
            panel.done('Opened')
        self.assertAlmostEqual(panel.hidden_at, 10.8)
        with patch('rosense.commands.helper.monotonic', return_value=10.5):
            panel.begin({'session': 5, 'origin': (1, 2)})
        self.assertIsNone(panel.hidden_at)
        self.assertEqual(panel.capture.session, 5)
        with patch('rosense.commands.helper.monotonic', return_value=11):
            panel.done('Focus blocked', error_category='CommandError')
        self.assertEqual(panel.hidden_at, 16)
