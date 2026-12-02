import json
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rosense.commands.parser import Application, Catalogue, Command, CommandError, load_preferences, parse, save_preferences
from rosense.commands.actions import DesktopActions
from rosense.commands.helper import CommandWindow
from rosense.commands.mode import CommandMode
from rosense.commands.protocol import Capture, Peer
from rosense.commands.surfshark import choose_location, location_shown, read_state
from rosense.core.engine import Engine, Frame


class TestParser(unittest.TestCase):
    def test_examples(self):
        cases = {
            'Open Notepad.': Command('open', 'Notepad'),
            'Please launch Surfshark!': Command('open', 'Surfshark'),
            'Open Edge and go to history': Command('history', app='edge'),
            'Open Chrome and show the history tab': Command('history', app='chrome'),
            'Open a new tab in the same browser': Command('new_tab', app='browser'),
            'Open a new tab': Command('new_tab', app='current'),
            'Open a new window': Command('new_window', app='current'),
            'Open a new tab in Notepad': Command('new_tab', app='notepad'),
            'Open a new window in Notepad': Command('new_window', app='notepad'),
            'Open Notepad in a new window': Command('new_window', app='notepad'),
            'Open Notepad and create a new tab': Command('new_tab', app='notepad'),
            'New Notepad tab': Command('new_tab', app='notepad'),
            'Notepad new window': Command('new_window', app='notepad'),
            'New tab in Note Pad': Command('new_tab', app='notepad'),
            'Open a new TextEdit tab': Command('new_tab', app='textedit'),
            'Search for C++ & Python': Command('search', 'C++ & Python', 'browser'),
            'Search the web for rainfall': Command('search', 'rainfall', 'browser'),
            'Open a Word document': Command('new_document', app='word'),
            'New Word document': Command('new_document', app='word'),
            'Open an Excel sheet': Command('new_document', app='excel'),
            'Create a new Excel workbook': Command('new_document', app='excel'),
            'Open file budget': Command('file', 'budget'),
            'Connect to Denver on Surfshark': Command('vpn_connect', 'Denver', 'surfshark'),
            'Surfshark connect to Denmark': Command('vpn_connect', 'Denmark', 'surfshark'),
            'Connect to Denver': Command('vpn_connect', 'Denver', 'surfshark'),
            'Switch to Denmark': Command('vpn_connect', 'Denmark', 'surfshark'),
            'Open Surfshark and connect to Denver': Command('vpn_connect', 'Denver', 'surfshark'),
            'Connect Surfshark': Command('vpn_quick_connect', app='surfshark'),
            'Connect to Surfshark': Command('vpn_quick_connect', app='surfshark'),
            'Surfshark quick connect': Command('vpn_quick_connect', app='surfshark'),
            'Disconnect Surfshark': Command('vpn_disconnect', app='surfshark'),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse(text), expected)

    def test_unknown_commands_do_not_become_shell_code(self):
        for text in ('', 'delete all files', 'shutdown', '__import__("os")', 'a'*2001, None):
            with self.subTest(text=text):
                with self.assertRaises(CommandError):
                    parse(text)
        # Even shell-like names remain an inert app-name argument.
        self.assertEqual(parse('open notepad; calc.exe'), Command('open', 'notepad; calc.exe'))

    def test_discovery_refreshes_on_miss_and_never_fuzzy_launches(self):
        discover = Mock(return_value=[Application('New Game', 'shell:AppsFolder\\game')])
        catalogue = Catalogue(discover, load_preferences(Path('nonexistent')))
        self.assertEqual(catalogue.resolve('new game').name, 'New Game')
        discover.assert_called_once()
        with self.assertRaises(CommandError):
            catalogue.resolve('new games')

    def test_ambiguous_app_requires_alias(self):
        catalogue = Catalogue(lambda: [], load_preferences(Path('nonexistent')))
        catalogue.entries = [Application('App', 'one'), Application('App', 'two')]
        with self.assertRaisesRegex(CommandError, 'More than one'):
            catalogue.resolve('app')

    def test_aliases_and_preferences_persist_and_corrupt_values_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'commands.json'
            preferences = load_preferences(path)
            preferences['files']['budget'] = str(Path(folder)/'budget.xlsx')
            preferences['shortcut'] = 'CTRL+ALT+SPACE'
            save_preferences(preferences, path)
            self.assertEqual(load_preferences(path), preferences)
            path.write_text('{"applications": {"x": 4}, "shortcut": []}')
            self.assertEqual(load_preferences(path)['applications'], {})
            path.write_text('broken')
            self.assertEqual(load_preferences(path)['files'], {})


class TestCommandGestures(unittest.TestCase):
    def setUp(self):
        self.events, self.commands = [], []
        self.engine = Engine(lambda *event: self.events.append(event), command_action=self.commands.append)
        self.step(0)

    def step(self, now, **kwargs):
        self.engine.step(Frame(**kwargs), now)

    def start(self):
        self.step(.1, l2=.8)
        self.step(.18)
        self.step(.3, l2=.8)

    def test_two_distinct_squeezes_start_once_then_single_press_finishes(self):
        self.start()
        self.assertEqual(self.commands, ['start'])
        self.assertEqual(self.engine.mode, 'COMMAND')
        self.step(.4, l2=.8)
        self.step(.5)
        self.step(.8, l2=.8)
        self.assertEqual(self.commands, ['start', 'finish'])
        self.assertEqual(self.events, [])

    def test_held_trigger_and_single_tap_never_activate(self):
        self.step(.1, l2=.8)
        for now in (.2, .3, .7, 1, 2):
            self.step(now, l2=.8)
        self.step(2.1)
        self.step(2.2, l2=.8)
        self.assertEqual(self.commands, [])
        self.step(2.25)
        self.step(3)
        self.assertEqual(self.commands, [])

    def test_expired_first_tap_and_analog_jitter_do_not_activate(self):
        self.step(.1, l2=.8)
        self.step(.2, l2=.5)
        self.step(.3, l2=.8)
        self.step(.4)
        self.step(.9, l2=.8)
        self.assertEqual(self.commands, [])

    def test_other_actions_interrupt_the_double_tap(self):
        self.step(.1, l2=.8)
        self.step(.15)
        self.step(.2, cross=True)
        self.step(.3, l2=.8)
        self.assertEqual(self.commands, [])
        self.assertIn(('key', 'ENTER', True), self.events)

    def test_r2_and_switcher_cannot_overlap_command(self):
        self.start()
        self.step(.4, r2=.8, create=True, cross=True, click=True, right_y=1, left_y=1)
        self.assertEqual(self.events, [])
        self.assertEqual(self.engine.mode, 'COMMAND')

    def test_l3_cancels_without_stopping_chat_or_sending_unrelated_escape(self):
        self.engine.stop_chat = Mock()
        self.start()
        self.engine.key('CTRL', True)
        self.step(.4, l3=True)
        self.assertEqual(self.commands, ['start', 'cancel'])
        self.assertFalse(self.engine.held_keys)
        self.assertFalse(self.engine.armed)
        self.engine.stop_chat.assert_not_called()
        self.assertNotIn(('key', 'ESC', True), self.events)

    def test_disconnect_releases_held_microphone_keys_and_requires_neutral(self):
        self.start()
        self.engine.key('CTRL', True)
        self.engine.key('WIN', True)
        self.engine.cleanup()
        self.assertEqual(self.events[-2:], [('key', 'WIN', False), ('key', 'CTRL', False)])
        self.step(.4, l2=.8)
        self.assertFalse(self.engine.armed)
        self.assertEqual(self.commands, ['start', 'cancel'])

    def test_existing_r2_hold_blocks_command_activation(self):
        self.step(.1, r2=.8)
        self.step(.2, r2=.8, l2=.8)
        self.step(.25, r2=.8)
        self.step(.3, r2=.8, l2=.8)
        self.assertEqual(self.commands, [])
        self.assertEqual(self.engine.held_keys, {'CTRL', 'WIN'})

    def test_create_is_in_neutral_gate(self):
        self.engine.cleanup()
        self.step(.1, create=True)
        self.assertFalse(self.engine.armed)

    def test_blocked_first_squeeze_cannot_be_reused_after_r2_release(self):
        self.step(.1, r2=.8, l2=.8)
        self.step(.15, l2=.8)
        self.step(.2)
        self.step(.3, l2=.8)
        self.assertEqual(self.commands, [])

    def test_edit_during_first_squeeze_invalidates_that_tap(self):
        self.step(.1, l2=.8)
        self.step(.15, l2=.8, cross=True)
        self.step(.2)
        self.step(.3, l2=.8)
        self.assertEqual(self.commands, [])


class TestCaptureAndTransport(unittest.TestCase):
    def test_waits_for_release_and_a_stable_final_transcript(self):
        capture = Capture()
        capture.begin(1, 0)
        capture.phase = 'listening'
        capture.update('Open', 1)
        self.assertFalse(capture.ready(5))
        capture.finish(5)
        capture.update('Open Note', 5.5)
        capture.update('Open Notepad', 6)
        self.assertFalse(capture.ready(6.49))
        self.assertTrue(capture.ready(6.51))
        capture.cancel()
        capture.update('Late transcript', 8)
        self.assertEqual(capture.text, '')
        self.assertFalse(capture.ready(9))

    def test_blank_and_abandoned_capture_timeout(self):
        capture = Capture()
        capture.begin(1, 0)
        capture.phase = 'listening'
        self.assertTrue(capture.expired(31))
        capture.finish(32)
        self.assertFalse(capture.ready(34))
        self.assertTrue(capture.expired(48))

    def test_json_transport_handles_partial_messages_and_eof(self):
        first, second = socket.socketpair()
        peer = Peer(first)
        try:
            second.sendall(b'{"session":')
            self.assertEqual(peer.poll(), [])
            second.sendall(b'1}\n{"event":"ready"}\n')
            self.assertEqual(peer.poll(), [{'session': 1}, {'event': 'ready'}])
            peer.send({'action': 'cancel'})
            self.assertEqual(json.loads(second.recv(100)), {'action': 'cancel'})
            second.close()
            with self.assertRaises(ConnectionError):
                peer.poll()
        finally:
            peer.close()
            second.close()

    def test_transport_rejects_oversized_and_non_object_messages(self):
        for payload in (b'[]\n', b'x'*40_000):
            first, second = socket.socketpair()
            peer = Peer(first)
            try:
                # macOS socketpair buffers can be smaller than the invalid frame.
                # Interleave a bounded writer with reads instead of filling a
                # blocking socket before the reader is allowed to run.
                second.settimeout(1)
                with self.assertRaises(ValueError):
                    for offset in range(0, len(payload), 1024):
                        second.sendall(payload[offset:offset+1024])
                        peer.poll()
            finally:
                peer.close()
                second.close()


class TestCommandLifecycle(unittest.TestCase):
    def setUp(self):
        self.shortcut = load_preferences(Path("nonexistent"))["shortcut"]
        self.keys = tuple(self.shortcut.split("+"))
        self.events = []
        self.engine = Engine(lambda *event: self.events.append(event))
        self.engine.step(Frame(), 0)
        self.apps = SimpleNamespace(capture_window=Mock(return_value=(123, 456)))
        self.mode = CommandMode(self.engine, self.apps)
        self.mode.peer = Mock()
        self.mode.peer.poll.return_value = []
        self.mode.authenticated = True
        self.mode.pid = 456
        self.mode.session = 1
        self.mode.serial = 1
        self.mode.phase = 'preparing'
        self.engine.mode = 'COMMAND'

    def ready(self):
        with patch.object(self.mode, 'helper_foreground', return_value=True):
            self.mode.handle({'event': 'ready', 'session': 1, 'shortcut': self.shortcut})
            self.mode.poll()

    def test_ready_checks_focus_holds_keys_then_finish_releases_in_reverse(self):
        self.ready()
        self.assertEqual(self.mode.phase, 'listening')
        self.assertEqual(self.engine.held_keys, set(self.keys))
        self.mode.request('finish')
        self.assertEqual(self.events[-len(self.keys):], [('key', key, False) for key in reversed(self.keys)])
        self.assertFalse(self.engine.held_keys)
        self.assertEqual(self.mode.phase, 'transcribing')

    def test_cancel_invalidates_old_helper_messages(self):
        self.ready()
        self.mode.cancel()
        self.mode.handle({'event': 'done', 'session': 1, 'message': 'must not appear'})
        self.mode.handle({'event': 'ready', 'session': 1, 'shortcut': self.shortcut})
        self.assertIsNone(self.mode.session)
        self.assertFalse(self.engine.held_keys)
        self.assertNotEqual(self.mode.notice, 'must not appear')

    def test_cannot_start_microphone_into_another_window(self):
        with patch.object(self.mode, 'helper_foreground', return_value=False):
            with self.assertRaises(CommandError):
                self.mode.handle({'event': 'ready', 'session': 1, 'shortcut': self.shortcut})
        self.assertEqual(self.events, [])

    def test_cooldown_avoids_turning_r2_into_wispr_hands_free(self):
        with patch('rosense.commands.mode.monotonic', return_value=10):
            self.engine.last_dictation_down = 9.8
            with patch.object(self.mode, 'helper_foreground', return_value=True):
                self.mode.handle({'event': 'ready', 'session': 1, 'shortcut': self.shortcut})
                self.mode.poll()
            self.assertEqual(self.events, [])

    def test_helper_crash_releases_keys(self):
        self.ready()
        self.mode.peer.poll.side_effect = ConnectionError('closed')
        self.mode.poll()
        self.assertIsNone(self.mode.peer)
        self.assertFalse(self.engine.held_keys)
        self.assertEqual(self.engine.mode, 'IDLE')

    def test_untrusted_handshake_rejected(self):
        self.mode.authenticated = False
        self.mode.token = 'secret'
        with self.assertRaises(ConnectionError):
            self.mode.handle({'event': 'hello', 'token': 'other', 'pid': 123})

    def test_direct_helper_gets_graceful_eof_cleanup_before_termination(self):
        process = Mock()
        process.poll.return_value = None
        self.mode.launcher = process
        self.mode.close()
        process.wait.assert_called_once_with(timeout=2)
        process.terminate.assert_not_called()
        self.assertIsNone(self.mode.launcher)


class TestDesktopActionGuards(unittest.TestCase):
    def setUp(self):
        self.desktop = DesktopActions.__new__(DesktopActions)
        self.desktop.cancelled = __import__('threading').Event()
        self.window = (123, 456)
        self.desktop.windows = SimpleNamespace(capture_window=Mock(return_value=self.window))
        self.desktop.input = Mock()
        self.desktop.input.modifiers_clear.return_value = True

    def test_focus_change_cancels_before_injecting(self):
        self.desktop.windows.capture_window.return_value = (999, 888)
        with self.assertRaises(CommandError):
            self.desktop.pulse(self.window, ('CTRL', 'T'))
        self.desktop.input.assert_not_called()

    def test_cancelled_action_never_injects(self):
        self.desktop.cancelled.set()
        with self.assertRaises(CommandError):
            self.desktop.pulse(self.window, ('CTRL', 'T'))
        self.desktop.input.assert_not_called()

    def test_failed_shortcut_releases_attempted_keys(self):
        def fail(kind, key, down):
            if key == 'T' and down:
                raise OSError('input rejected')
        self.desktop.input.side_effect = fail
        with self.assertRaises(OSError):
            self.desktop.pulse(self.window, ('CTRL', 'T'))
        self.assertEqual(self.desktop.input.call_args_list[-2].args, ('key', 'T', False))
        self.assertEqual(self.desktop.input.call_args_list[-1].args, ('key', 'CTRL', False))

    def test_search_encodes_text_as_url_data(self):
        self.desktop.browser = Mock(return_value=self.window)
        self.desktop.navigate = Mock()
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.desktop.execute(parse('search for C++ & Python'))
        self.desktop.navigate.assert_called_once_with(self.window, 'CTRL',
            'https://www.google.com/search?q=C%2B%2B+%26+Python')

    def test_exact_location_is_required_and_ambiguous_names_are_rejected(self):
        item = lambda name: SimpleNamespace(window_text=lambda: name)
        denver, denmark = item('Denver'), item('Denmark')
        self.assertIs(choose_location([denver, denmark], 'denver'), denver)
        for name, items in (('Denbo', [denver, denmark]), ('Denver', [denver, item('Denver')])):
            with self.assertRaises(CommandError):
                choose_location(items, name)

    def test_duplicate_office_registrations_prefer_the_concrete_executable(self):
        apps = [Application('Word', 'shell:AppsFolder\\word', 'winword.exe'),
                Application('Microsoft Word', 'C:/Office/Winword.exe', 'winword.exe'),
                Application('New Game', 'shell:AppsFolder\\game')]
        with patch('rosense.commands.actions.discover_apps', return_value=apps):
            result = DesktopActions.discover()
        self.assertEqual(result, apps[1:])

    def test_mac_new_document_uses_command_n(self):
        self.desktop.catalogue = Mock()
        self.desktop.activate = Mock(return_value=123)
        self.desktop.pulse = Mock()
        with patch('rosense.commands.actions.sys.platform', 'darwin'):
            self.desktop.execute(parse('New Word document'))
        self.desktop.catalogue.resolve.assert_called_once_with('word')
        self.desktop.pulse.assert_called_once_with(123, ('CMD', 'N'))

    def test_mac_safari_history_uses_its_native_shortcut(self):
        self.desktop.browser = Mock(return_value=123)
        self.desktop.identity = Mock(return_value='safari')
        self.desktop.pulse = Mock()
        with patch('rosense.commands.actions.sys.platform', 'darwin'):
            self.desktop.execute(parse('Open Safari and go to history'))
        self.desktop.pulse.assert_called_once_with(123, ('CMD', 'Y'))


class TestCaptureWindowLifecycle(unittest.TestCase):
    def setUp(self):
        self.window = CommandWindow.__new__(CommandWindow)
        self.window.capture = Capture()
        self.window.capture.begin(1, 0)
        self.window.capture.phase = 'listening'
        self.window.root = Mock()
        self.window.text = Mock()
        self.window.status = Mock()
        self.window.desktop = Mock()
        self.window.peer = Mock()
        self.window.finish_button = Mock()
        self.window.run_button = Mock()
        self.window.settings_button = Mock()
        self.window.quarantine_until = None

    def test_cancel_keeps_the_private_sink_and_never_executes_late_text(self):
        self.window.cancel(quarantine=True)
        self.window.root.withdraw.assert_not_called()
        self.assertEqual(self.window.capture.phase, 'quarantine')
        self.assertIsNone(self.window.capture.session)
        self.window.capture.update('Open Notepad', 50)
        self.assertEqual(self.window.capture.text, '')
        self.window.desktop.cancelled.set.assert_called_once()

    def test_quarantine_blocks_a_new_session(self):
        self.window.cancel(quarantine=True)
        self.window.begin({'session': 2})
        self.assertEqual(self.window.capture.phase, 'quarantine')
        self.window.peer.send.assert_called_once()
        self.assertEqual(self.window.peer.send.call_args.args[0]['session'], 2)

    def test_provider_dismissal_releases_escape_even_if_cancel_flag_is_set(self):
        self.window.focused = Mock(return_value=True)
        self.window.dismiss_provider()
        self.assertEqual([c.args for c in self.window.desktop.input.call_args_list],
                         [('key', 'ESC', True), ('key', 'ESC', False)])

    def test_provider_dismissal_never_sends_escape_to_an_unrelated_app(self):
        self.window.focused = Mock(return_value=False)
        self.window.provider_foreground = Mock(return_value=False)
        self.window.dismiss_provider()
        self.window.desktop.input.assert_not_called()


class TestUnicodeOutput(unittest.TestCase):
    def test_windows_unicode_preserves_surrogate_pairs_and_releases_each_unit(self):
        from rosense.platform.windows.input import WindowsInput
        output = WindowsInput.__new__(WindowsInput)
        sent = []
        output.send = lambda item: sent.append((item.ki.wVk, item.ki.wScan, item.ki.dwFlags))
        output.type_text('A\U0001f642')
        self.assertEqual(sent, [(0, 65, 4), (0, 65, 6),
                                (0, 0xd83d, 4), (0, 0xd83d, 6),
                                (0, 0xde42, 4), (0, 0xde42, 6)])

    def test_windows_failed_unicode_down_still_attempts_release(self):
        from rosense.platform.windows.input import WindowsInput
        output = WindowsInput.__new__(WindowsInput)
        flags = []
        def send(item):
            flags.append(item.ki.dwFlags)
            if item.ki.dwFlags == 4:
                raise OSError('rejected')
        output.send = send
        with self.assertRaises(OSError):
            output.type_text('A')
        self.assertEqual(flags, [4, 6])

    def test_mac_unicode_uses_native_utf16_with_no_clipboard(self):
        from rosense.platform.macos.input import MacInput
        output = MacInput.__new__(MacInput)
        output.cg, output.post = Mock(), Mock()
        output.cg.CGEventCreateKeyboardEvent.side_effect = [1, 2, 3, 4]
        output.type_text('A\U0001f642')
        records = [(call.args[0], call.args[1], list(call.args[2]))
                   for call in output.cg.CGEventKeyboardSetUnicodeString.call_args_list]
        self.assertEqual(records, [(1,1,[65]), (2,1,[65]), (3,2,[0xd83d,0xde42]), (4,2,[0xd83d,0xde42])])


class TestSurfsharkAdapter(unittest.TestCase):
    @staticmethod
    def label(name, visible=True):
        return SimpleNamespace(window_text=lambda: name, is_visible=lambda: visible,
            rectangle=lambda:SimpleNamespace(left=500,top=80,right=590,bottom=105))

    def setUp(self):
        self.desktop = Mock()
        self.desktop.settings = {'vpn_locations': {}}
        self.clock = 0.
        self.desktop.wait.side_effect = self.advance
        self.search = Mock()
        self.search.element_info.name = 'Search locations'
        self.search.rectangle.return_value = SimpleNamespace(left=3,top=17,right=246,bottom=59)
        self.location = Mock()
        self.location.element_info.control_type = 'Button'
        self.location.window_text.return_value = 'Denver'
        self.app = Mock()
        self.app.descendants.side_effect = lambda **kw: (
            [self.search] if kw.get('control_type') == 'Edit' else
            [self.label('Connected'), self.label('Denver')]
            if kw.get('control_type') == 'Text' else [self.location])
        self.wrapper = Mock()
        self.wrapper.window.return_value.wrapper_object.return_value = self.app
        self.pythoncom = Mock()

    def advance(self, seconds):
        self.clock += seconds

    def execute(self, command):
        from rosense.commands.surfshark import run
        with patch.dict('sys.modules', {'pythoncom': self.pythoncom,
                                       'pywinauto': SimpleNamespace(Desktop=lambda **kw: self.wrapper)}), \
                patch('rosense.commands.surfshark.monotonic', side_effect=lambda:self.clock):
            return run(command, (123, 456), self.desktop)

    def test_exact_location_connection_is_verified(self):
        message = self.execute(Command('vpn_connect', 'Denver', 'surfshark'))
        self.search.set_edit_text.assert_called_once_with('Denver')
        self.location.invoke.assert_called_once()
        self.assertIn('reports connected', message)
        self.pythoncom.CoUninitialize.assert_called_once()

    def test_unknown_location_does_not_invoke_a_near_match(self):
        with self.assertRaises(CommandError):
            self.execute(Command('vpn_connect', 'Denbo', 'surfshark'))
        self.location.invoke.assert_not_called()
        self.pythoncom.CoUninitialize.assert_called_once()

    def test_multiple_search_fields_do_not_guess(self):
        self.app.descendants.side_effect = None
        self.app.descendants.return_value = [self.search, self.search]
        with self.assertRaises(CommandError):
            self.execute(Command('vpn_connect', 'Denver', 'surfshark'))
        self.search.set_edit_text.assert_not_called()

    def test_disconnect_checks_resulting_state(self):
        button = Mock()
        button.window_text.return_value = 'Disconnect'
        self.app.descendants.side_effect = lambda **kw: [button] if kw.get('control_type') == 'Button' else [
            self.label('Not connected')]
        self.assertIn('reports disconnected', self.execute(Command('vpn_disconnect', app='surfshark')))
        button.invoke.assert_called_once()

    def test_quick_connect_uses_one_visible_button_and_verifies_connected(self):
        button = Mock()
        button.window_text.return_value = 'Quick-connect'
        statuses = iter([[self.label('Not connected')], [self.label('Connected to Denver')]])
        self.app.descendants.side_effect = lambda **kw: ([button] if kw.get('control_type') == 'Button'
                                                        else next(statuses))
        message = self.execute(parse('Connect Surfshark'))
        button.invoke.assert_called_once()
        self.search.set_edit_text.assert_not_called()
        self.assertIn('reports connected using Quick-connect', message)

    def test_quick_connect_does_not_change_an_existing_connection(self):
        self.assertIn('already reports connected', self.execute(parse('Connect Surfshark')))
        self.location.invoke.assert_not_called()

    def test_requested_location_never_falls_back_to_quick_connect(self):
        quick = Mock()
        quick.window_text.return_value = 'Quick-connect'
        quick.element_info.control_type = 'Button'
        self.app.descendants.side_effect = lambda **kw: [] if kw.get('control_type') == 'Edit' else [quick]
        with self.assertRaisesRegex(CommandError, 'location search'):
            self.execute(parse('Connect to Denver'))
        quick.invoke.assert_not_called()

    def test_hidden_statuses_and_conflicting_statuses_are_not_success(self):
        self.app.descendants.side_effect = None
        self.app.descendants.return_value = [self.label('Connected', visible=False), self.label('Not connected')]
        self.assertEqual(read_state(self.app)[0], 'disconnected')
        self.app.descendants.return_value = [self.label('Connected'), self.label('Not connected')]
        self.assertEqual(read_state(self.app)[0], 'unknown')

    def test_combined_location_status_is_supported_without_substring_guesses(self):
        self.assertTrue(location_shown({'connected to United States, Denver'}, 'Denver'))
        self.assertTrue(location_shown({'united states — denver'}, 'United States'))
        self.assertFalse(location_shown({'denmark'}, 'Den'))
        self.assertFalse(location_shown({'denver'}, 'Denbo'))


class TestEditorCommands(unittest.TestCase):
    def setUp(self):
        self.desktop = DesktopActions.__new__(DesktopActions)
        self.desktop.cancelled = __import__('threading').Event()
        self.desktop.editor = Mock(return_value=(123, 456))
        self.desktop.browser = Mock(return_value=(789, 100))
        self.desktop.pulse = Mock()
        self.desktop.identity = Mock(return_value='notepad.exe')

    def test_notepad_tab_and_window_have_distinct_shortcuts(self):
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.desktop.execute(parse('Open a new tab in Notepad'))
            self.desktop.execute(parse('Open Notepad in a new window'))
        self.assertEqual([call.args for call in self.desktop.pulse.call_args_list],
                         [((123,456), ('CTRL','N')), ((123,456), ('CTRL','SHIFT','N'))])
        self.desktop.browser.assert_not_called()

    def test_unqualified_new_tab_uses_original_notepad(self):
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.desktop.execute(parse('Open a new tab'), origin=(123,456))
        self.desktop.editor.assert_called_once_with('current', (123,456))
        self.desktop.pulse.assert_called_once_with((123,456), ('CTRL','N'))
        self.desktop.browser.assert_not_called()

    def test_explicit_browser_tab_does_not_target_notepad(self):
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.desktop.execute(parse('Open a new tab in the same browser'), origin=(123,456))
        self.desktop.editor.assert_not_called()
        self.desktop.pulse.assert_called_once_with((789,100), ('CTRL','T'))

    def test_browser_tab_and_window_continue_to_work(self):
        self.desktop.identity.return_value = 'msedge.exe'
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.desktop.execute(parse('Open a new tab'), origin=(789,100))
            self.desktop.execute(parse('Open a new window'), origin=(789,100))
        self.assertEqual([call.args for call in self.desktop.pulse.call_args_list],
                         [((789,100), ('CTRL','T')), ((789,100), ('CTRL','N'))])

    def test_mac_new_editor_window_explicitly_bypasses_tab_preference(self):
        with patch('rosense.commands.actions.sys.platform', 'darwin'):
            self.desktop.execute(parse('Open a new window in TextEdit'))
        self.desktop.pulse.assert_called_once_with((123,456), ('ALT','CMD','N'))

    def test_mac_new_tab_uses_file_menu_and_not_show_fonts_shortcut(self):
        self.desktop.editor.return_value = 123
        self.desktop.guard = Mock()
        with patch('rosense.commands.actions.sys.platform', 'darwin'), patch('rosense.commands.actions.subprocess.run') as run:
            run.return_value.returncode = 0
            self.desktop.execute(parse('Open a new tab in TextEdit'))
        self.assertIn('menu item "New Tab"', run.call_args.args[0][2])
        self.assertEqual(run.call_args.args[0][-1], '123')
        self.desktop.pulse.assert_not_called()

    def test_editor_reuses_the_original_window_when_multiple_are_open(self):
        del self.desktop.editor
        self.desktop.catalogue = Mock()
        self.desktop.matches = Mock(return_value=True)
        self.desktop.focus_window = Mock()
        self.desktop.windows = SimpleNamespace(capture_window=lambda:(123,456))
        self.desktop.guard = Mock()
        self.desktop.activate = Mock()
        with patch('rosense.commands.actions.sys.platform', 'win32'):
            self.assertEqual(self.desktop.editor('notepad', (123,456)), (123,456))
        self.desktop.activate.assert_not_called()
        self.desktop.focus_window.assert_called_once_with((123,456))


if __name__ == '__main__':
    unittest.main()
