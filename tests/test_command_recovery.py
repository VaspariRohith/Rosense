"""Command replacement, cancellation and foreground handoff regressions.

All desktop actions are mocked: these checks never focus a real application.
"""
from queue import Queue
import threading
import unittest
from unittest.mock import Mock, patch

from rosense.commands.actions import DesktopActions
from rosense.commands.helper import CommandWindow
from rosense.commands.mode import CommandMode
from rosense.commands.parser import Application, CommandError, parse
from rosense.commands.protocol import Capture
from rosense.core.engine import Engine


def mapper(phase):
    engine = Engine(lambda *event: None)
    engine.armed = True
    engine.mode = 'COMMAND'
    mode = CommandMode(engine, Mock())
    mode.peer = Mock()
    mode.peer.poll.return_value = []
    mode.authenticated = True
    mode.session = mode.serial = 1
    mode.phase = phase
    mode.launch = Mock()
    return mode


def panel():
    window = CommandWindow.__new__(CommandWindow)
    window.capture = Capture()
    window.capture.begin(1, 0)
    window.capture.phase = 'executing'
    for name in ('root', 'text', 'status', 'desktop', 'peer', 'finish_button',
                 'run_button', 'settings_button'):
        setattr(window, name, Mock())
    window.worker = Mock()
    window.worker.is_alive.return_value = True
    window.pending_begin = None
    window.worker_deadline = None
    window.quarantine_until = window.hidden_at = window.focus_deadline = None
    window.focus_candidate_at = None
    window.origin = (10, 20)
    window.results = Queue()
    window.closed = False
    window.show = Mock()  # Never focus a real native window in this fixture.
    return window


class TestCommandRecovery(unittest.TestCase):
    def test_start_cannot_overwrite_an_active_session(self):
        mode = mapper('executing')
        mode.request('start')
        self.assertEqual(mode.session, 1)
        self.assertEqual(mode.phase, 'executing')
        mode.launch.assert_not_called()

    def test_cancelling_before_the_microphone_starts_needs_no_quarantine(self):
        mode = mapper('preparing')
        with patch('rosense.commands.mode.monotonic', return_value=10):
            mode.cancel()
        self.assertEqual(mode.cooldown, 0)

    def test_expired_quarantine_clears_the_wait_message(self):
        mode = mapper('listening')
        with patch('rosense.commands.mode.monotonic', return_value=10):
            mode.cancel()
        with patch('rosense.commands.mode.monotonic', return_value=26):
            mode.poll()
        self.assertEqual(mode.cooldown, 0)
        self.assertIn('Ready for a new command', mode.notice)

    def test_cancelling_an_action_does_not_start_a_voice_quarantine(self):
        mode = mapper('executing')
        with patch('rosense.commands.mode.monotonic', return_value=10):
            mode.cancel()
        self.assertLessEqual(mode.cooldown, 10)
        mode.peer.send.assert_called_with({'action': 'cancel', 'session': 1, 'quarantine': False})

    def test_next_command_can_start_after_cancelling_an_action(self):
        mode = mapper('executing')
        with patch('rosense.commands.mode.monotonic', return_value=10):
            mode.cancel()
            mode.request('start')
        self.assertEqual(mode.phase, 'preparing')
        self.assertEqual(mode.session, 2)
        mode.launch.assert_called_once()

    def test_voice_cancellation_still_protects_late_text_with_visible_time(self):
        mode = mapper('listening')
        with patch('rosense.commands.mode.monotonic', return_value=10):
            mode.cancel()
        self.assertEqual(mode.cooldown, 25)
        with patch('rosense.commands.mode.monotonic', return_value=11):
            mode.request('start')
        self.assertIn('14s', mode.notice)
        mode.launch.assert_not_called()

    def test_new_command_waits_for_the_old_worker_instead_of_being_dropped(self):
        window = panel()
        message = {'action': 'begin', 'session': 2, 'origin': [30, 40]}
        with patch('rosense.commands.helper.monotonic', return_value=10):
            window.begin(message)
        self.assertEqual(window.capture.phase, 'waiting_worker')
        self.assertEqual(window.capture.session, 2)
        window.desktop.cancelled.set.assert_called()
        window.worker.is_alive.return_value = False
        with patch('rosense.commands.helper.monotonic', return_value=11):
            window.advance_pending(11)
        self.assertEqual(window.capture.phase, 'preparing')
        self.assertEqual(window.origin, (30, 40))
        self.assertIsNone(window.pending_begin)

    def test_worker_wait_has_a_bounded_visible_failure(self):
        window = panel()
        with patch('rosense.commands.helper.monotonic', return_value=10):
            window.begin({'action': 'begin', 'session': 2})
        window.advance_pending(16)
        self.assertIsNone(window.pending_begin)
        self.assertEqual(window.capture.phase, 'done')
        message = window.peer.send.call_args.args[0]
        self.assertEqual(message['session'], 2)
        self.assertIn('stopping', message['message'])

    def test_cancel_discards_a_queued_replacement(self):
        window = panel()
        with patch('rosense.commands.helper.monotonic', return_value=10):
            window.begin({'action': 'begin', 'session': 2})
        window.cancel()
        self.assertIsNone(window.pending_begin)
        self.assertIsNone(window.capture.session)

    def test_old_result_cannot_finish_the_queued_new_session(self):
        window = panel()
        with patch('rosense.commands.helper.monotonic', return_value=10):
            window.begin({'action': 'begin', 'session': 2})
        window.results.put((1, 'Old result'))
        window.peer.poll.return_value = []
        with patch('rosense.commands.helper.monotonic', return_value=11):
            window.tick()
        self.assertEqual(window.capture.session, 2)
        self.assertEqual(window.capture.phase, 'waiting_worker')

    def test_execute_does_not_hide_the_foreground_window_before_handoff(self):
        window = panel()
        window.worker = None
        with patch('rosense.commands.helper.threading.Thread'):
            window.execute(parse('Open Notepad'))
        window.root.withdraw.assert_not_called()


class TestAppForegroundRecovery(unittest.TestCase):
    def setUp(self):
        self.desktop = DesktopActions.__new__(DesktopActions)
        self.desktop.cancelled = threading.Event()
        self.target = (100, 200)
        self.owner = (10, 20)
        self.current = self.owner
        self.clock = 0
        self.desktop.windows = Mock()
        self.desktop.windows.capture_window.side_effect = lambda: self.current
        self.desktop.windows.user32.IsWindow.return_value = True
        self.desktop.windows.user32.IsIconic.return_value = False
        self.desktop.matches = lambda window, entry: window == self.target
        self.desktop.find = Mock(return_value=self.target)
        self.desktop.wait = lambda seconds: setattr(self, 'clock', self.clock+seconds)
        self.entry = Application('Notepad', 'notepad.exe', 'notepad.exe')
        self.platform = patch('rosense.commands.actions.sys.platform', 'win32')
        self.platform.start()
        self.addCleanup(self.platform.stop)
        self.time = patch('rosense.commands.actions.monotonic', side_effect=lambda: self.clock)
        self.time.start()
        self.addCleanup(self.time.stop)

    def test_existing_app_is_focused_without_relaunch_and_retries_are_bounded(self):
        attempts = []
        def focus(hwnd):
            attempts.append(hwnd)
            if len(attempts) == 2:
                self.current = self.target
            return self.current == self.target
        self.desktop.windows.user32.SetForegroundWindow.side_effect = focus
        with patch('rosense.commands.actions.os.startfile', create=True) as launch:
            self.assertEqual(self.desktop.activate(self.entry), self.target)
        launch.assert_not_called()
        self.assertEqual(attempts, [100, 100])
        self.desktop.windows.user32.ShowWindowAsync.assert_not_called()

    def test_blocked_focus_fails_promptly_instead_of_waiting_ten_seconds(self):
        self.desktop.windows.user32.SetForegroundWindow.return_value = False
        with self.assertRaises(CommandError):
            self.desktop.focus_window(self.target)
        self.assertLess(self.clock, 2)

    def test_user_focus_change_stops_retries(self):
        self.desktop.windows.user32.SetForegroundWindow.return_value = False
        def wait(seconds):
            self.clock += seconds
            self.current = (999, 777)
        self.desktop.wait = wait
        with self.assertRaises(CommandError):
            self.desktop.focus_window(self.target)
        self.assertEqual(self.desktop.windows.user32.SetForegroundWindow.call_count, 1)

    def test_a_new_app_window_created_in_background_gets_focused(self):
        self.desktop.find.side_effect = [None, None, self.target]
        def focus(hwnd):
            self.current = self.target
            return True
        self.desktop.windows.user32.SetForegroundWindow.side_effect = focus
        with patch('rosense.commands.actions.os.startfile', create=True) as launch:
            self.assertEqual(self.desktop.activate(self.entry), self.target)
        launch.assert_called_once_with(self.entry.target)
        self.desktop.windows.user32.SetForegroundWindow.assert_called_once_with(100)

    def test_mac_activation_permission_failure_is_reported(self):
        with patch('rosense.commands.actions.sys.platform', 'darwin'), \
             patch('rosense.commands.actions.subprocess.run', return_value=Mock(returncode=1)):
            with self.assertRaisesRegex(CommandError, 'Accessibility/Automation'):
                self.desktop.focus_window(123)
