import unittest
from unittest.mock import Mock, patch
from rosense.platform.windows.apps import Applications
from rosense.platform.macos.apps import MacApplications
from rosense.core.engine import Engine, Frame
from rosense.platform.windows.input import WindowsInput


class TestApplications(unittest.TestCase):
    def test_single_r3_sends_capture_shortcut_through_owned_keyboard_input(self):
        output = WindowsInput.__new__(WindowsInput)
        events = []
        output.send = Mock()
        def emit(*event):
            events.append(event)
            output(*event)
        engine = Engine(emit)
        engine.step(Frame(), 0)
        engine.step(Frame(r3=True), .1)
        engine.step(Frame(), .15)
        engine.step(Frame(r3=True), .2)
        self.assertEqual(events, [('key', 'WIN', True), ('key', 'SHIFT', True),
                                 ('key', 'S', True), ('key', 'S', False),
                                 ('key', 'SHIFT', False), ('key', 'WIN', False)])
        self.assertEqual(output.send.call_count, 6)
        self.assertFalse(engine.held_keys)
        self.assertEqual(engine.mode, 'SNIP_OPENING')

    def setUp(self):
        self.apps = Applications.__new__(Applications)
        self.apps.targets = {'browser': {'target': r'C:\Browser\browser.exe', 'titles': ['Microsoft Edge']}}
        self.apps.last_launch = {}
        self.apps.notice = ''
        self.apps.user32 = Mock()
        self.apps.callback_type = lambda callback: callback
        self.apps.user32.EnumWindows.side_effect = lambda callback, unused: callback(123, 0)
        self.apps.user32.GetWindowTextW.side_effect = lambda window, text, size: setattr(text, 'value', 'Current page')
        self.apps.user32.GetClassNameW.side_effect = lambda window, text, size: setattr(text, 'value', 'BrowserWindow')
        self.apps.user32.IsWindowVisible.return_value = True
        self.apps.user32.IsIconic.return_value = False
        self.apps.window_executable = Mock(return_value=r'C:\Browser\browser.exe')

    def test_existing_browser_is_focused_repeatedly_without_launch(self):
        with patch('rosense.platform.windows.apps.os.startfile', create=True) as launch:
            self.apps.activate('browser')
            self.apps.activate('browser')
        self.assertEqual(self.apps.user32.SetForegroundWindow.call_count, 2)
        launch.assert_not_called()

    def test_focus_denial_does_not_open_another_tab(self):
        self.apps.user32.SetForegroundWindow.return_value = False
        with patch('rosense.platform.windows.apps.os.startfile', create=True) as launch:
            self.apps.activate('browser')
        launch.assert_not_called()
        self.assertIn('blocked focus', self.apps.notice)

    def test_invisible_title_character_is_ignored(self):
        self.apps.window_executable.return_value = ''
        self.apps.user32.GetWindowTextW.side_effect = lambda window, text, size: setattr(text, 'value', 'Page - Microsoft\u200b Edge')
        with patch('rosense.platform.windows.apps.os.startfile', create=True) as launch:
            self.apps.activate('browser')
        self.apps.user32.SetForegroundWindow.assert_called_once_with(123)
        launch.assert_not_called()

    def test_mac_browser_activates_application_without_url(self):
        with patch('rosense.platform.macos.apps.subprocess.run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '/Applications/Safari.app\n'
            apps = MacApplications({'applications': {'browser': {'target': 'https://www.google.com'}}})
        with patch('rosense.platform.macos.apps.subprocess.Popen') as launch:
            apps.activate('browser')
        launch.assert_called_once_with(['open', '-a', '/Applications/Safari.app'])
