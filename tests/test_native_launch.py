import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from rosense.platform.windows.apps import Applications, discover_windows_apps, load_settings, refresh_native_targets


class TestAppDiscovery(unittest.TestCase):
    def test_registered_chatgpt_is_accepted_despite_codex_package_id(self):
        entries = [{'Name': 'ChatGPT', 'AppID': 'OpenAI.Codex_family!App'},
                   {'Name': 'Codex', 'AppID': 'Other.Codex!App'},
                   {'Name': 'ChatGPT Chrome native host', 'AppID': 'OpenAI.Codex_family!Host'}]
        with patch('rosense.platform.windows.apps.subprocess.run', return_value=Mock(returncode=0, stdout=json.dumps(entries))):
            self.assertEqual(discover_windows_apps(), {'chatgpt':'shell:AppsFolder\\OpenAI.Codex_family!App'})

    def test_startapps_single_result_and_invalid_entries(self):
        for entries, expected in (({'Name':'ChatGPT','AppID':'Native!App'}, {'chatgpt':'shell:AppsFolder\\Native!App'}),
                                  ([None, {'Name':'ChatGPT'}, {'Name':'Claude','AppID':None}], {})):
            with self.subTest(entries=entries), patch('rosense.platform.windows.apps.subprocess.run', return_value=Mock(returncode=0, stdout=json.dumps(entries))):
                self.assertEqual(discover_windows_apps(), expected)

    def test_discovery_failure_preserves_existing_targets(self):
        with patch('rosense.platform.windows.apps.subprocess.run', side_effect=OSError('unavailable')):
            self.assertEqual(discover_windows_apps(), {})
        apps={'chatgpt':{'target':'https://chatgpt.com'}}
        self.assertFalse(refresh_native_targets(apps, {}))
        self.assertEqual(apps['chatgpt']['target'],'https://chatgpt.com')

    def test_existing_web_fallback_is_migrated_and_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            config=Path(directory)/'settings.json'
            config.write_text(json.dumps({'applications':{'chatgpt':{'target':'https://chatgpt.com','titles':['ChatGPT']}}}))
            target='shell:AppsFolder\\OpenAI.Codex_family!App'
            with patch('rosense.platform.windows.apps.CONFIG',config), patch('rosense.platform.windows.apps.sys.platform','win32'), patch('rosense.platform.windows.apps.discover_windows_apps',return_value={'chatgpt':target}):
                self.assertEqual(load_settings()['applications']['chatgpt']['target'],target)
                self.assertEqual(load_settings()['applications']['chatgpt']['target'],target)
            self.assertEqual(json.loads(config.read_text())['applications']['chatgpt']['target'],target)
            self.assertFalse(config.with_suffix('.json.tmp').exists())

    def test_custom_targets_are_preserved_and_generated_targets_can_refresh(self):
        for target in (r'C:\Custom\ChatGPT.exe','https://chatgpt.com/g/my-custom-gpt','custom-chatgpt:'):
            apps={'chatgpt':{'target':target}}
            self.assertFalse(refresh_native_targets(apps,{'chatgpt':'shell:AppsFolder\\New!App'}))
            self.assertEqual(apps['chatgpt']['target'],target)
        apps={'chatgpt':{'target':'shell:AppsFolder\\Old!App','discovered_target':'shell:AppsFolder\\Old!App'}}
        self.assertTrue(refresh_native_targets(apps,{'chatgpt':'shell:AppsFolder\\New!App'}))
        self.assertEqual(apps['chatgpt']['target'],'shell:AppsFolder\\New!App')


class TestNativeChatGPTActivation(unittest.TestCase):
    def setUp(self):
        self.apps=Applications.__new__(Applications)
        self.target='shell:AppsFolder\\OpenAI.Codex_family!App'
        self.apps.targets={'chatgpt':{'target':self.target,'titles':['ChatGPT']}}
        self.apps.last_launch={}
        self.apps.notice=''
        self.apps.user32=Mock()
        self.apps.callback_type=lambda fn:fn
        self.apps.user32.IsWindowVisible.return_value=True
        self.apps.user32.IsIconic.return_value=False
        self.apps.user32.SetForegroundWindow.return_value=True
        self.apps.user32.GetClassNameW.side_effect=lambda window,text,size:setattr(text,'value','Chrome_WidgetWin_1')
        self.apps.user32.GetWindowTextW.side_effect=lambda window,text,size:setattr(text,'value','ChatGPT')
        self.apps.window_executable=Mock(side_effect=lambda window:r'C:\Browser\msedge.exe' if window==11 else r'C:\WindowsApps\Native\ChatGPT.exe')

    def enumerate(self, *windows):
        self.apps.user32.EnumWindows.side_effect=lambda callback,unused:[callback(window,0) for window in windows]

    def test_browser_tab_is_ignored_when_desktop_app_is_closed(self):
        self.enumerate(11)
        with patch('rosense.platform.windows.apps.os.startfile',create=True) as web,patch('rosense.platform.windows.apps.subprocess.Popen') as launch:
            self.apps.activate('chatgpt')
        web.assert_not_called()
        launch.assert_called_once()
        self.assertEqual(launch.call_args.args[0],['explorer.exe',self.target])
        self.apps.user32.SetForegroundWindow.assert_not_called()

    def test_desktop_app_is_focused_even_with_chatgpt_browser_tab_first(self):
        self.enumerate(11,22)
        with patch('rosense.platform.windows.apps.os.startfile',create=True) as web,patch('rosense.platform.windows.apps.subprocess.Popen') as launch:
            self.apps.activate('chatgpt')
        self.apps.user32.SetForegroundWindow.assert_called_once_with(22)
        launch.assert_not_called()
        web.assert_not_called()

    def test_minimized_app_restores_without_relaunch_and_focus_denial_does_not_duplicate(self):
        self.enumerate(22)
        self.apps.user32.IsIconic.return_value=True
        self.apps.user32.SetForegroundWindow.return_value=False
        with patch('rosense.platform.windows.apps.subprocess.Popen') as launch:
            self.apps.activate('chatgpt')
        self.apps.user32.ShowWindowAsync.assert_called_once_with(22,9)
        launch.assert_not_called()
        self.assertIn('blocked focus',self.apps.notice)

    def test_custom_executable_is_matched_by_process_instead_of_browser_title(self):
        self.apps.targets['chatgpt']['target']=r'C:\Custom\PrivateChat.exe'
        self.apps.window_executable.side_effect=lambda window:r'C:\Browser\msedge.exe' if window==11 else r'C:\Custom\PrivateChat.exe'
        self.enumerate(11,22)
        self.apps.activate('chatgpt')
        self.apps.user32.SetForegroundWindow.assert_called_once_with(22)


if __name__=='__main__':
    unittest.main()
