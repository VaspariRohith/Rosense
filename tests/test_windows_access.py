import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
from types import SimpleNamespace
import unittest
import json
import os
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import Mock, patch

from rosense.app import App
import rosense.app as app_module
from rosense.core.engine import Engine, Frame
from rosense.platform.windows.access import WindowsIntegrity, request_administrator


class TestIntegrityBoundary(unittest.TestCase):
    def setUp(self):
        self.check=WindowsIntegrity.__new__(WindowsIntegrity)
        self.check.user=Mock()
        self.check.kernel=Mock()
        self.check.user.GetForegroundWindow.return_value=123
        self.check.user.GetWindowThreadProcessId.side_effect=lambda window,pid:C.cast(pid,C.POINTER(W.DWORD)).__setitem__(0,456)
        self.check.kernel.OpenProcess.return_value=789
        self.check.level=0x2000
        self.check.last_target=None
        self.check.allowed=False

    def test_medium_process_cannot_control_elevated_target_but_high_can(self):
        self.check.process_level=Mock(return_value=0x3000)
        self.assertFalse(self.check.foreground_allowed())
        self.check.level=0x3000
        self.check.last_target=None
        self.assertTrue(self.check.foreground_allowed())
        self.check.kernel.CloseHandle.assert_called_with(789)

    def test_target_query_is_cached_until_focus_changes(self):
        self.check.process_level=Mock(return_value=0x2000)
        self.assertTrue(self.check.foreground_allowed())
        self.assertTrue(self.check.foreground_allowed())
        self.check.process_level.assert_called_once()
        self.check.user.GetForegroundWindow.return_value=124
        self.check.process_level.return_value=0x3000
        self.assertFalse(self.check.foreground_allowed())

    def test_secure_desktop_and_inaccessible_process_pause(self):
        self.check.user.GetForegroundWindow.return_value=None
        self.assertFalse(self.check.foreground_allowed())
        self.check.user.GetForegroundWindow.return_value=123
        self.check.kernel.OpenProcess.return_value=None
        self.assertFalse(self.check.foreground_allowed())


class TestProtectedWindowRecovery(unittest.TestCase):
    def setUp(self):
        self.events=[]
        self.app=App.__new__(App)
        self.app.output=SimpleNamespace(foreground_allowed=Mock(return_value=True))
        self.app.engine=Engine(lambda *event:self.events.append(event))
        self.app.access_blocked=False
        self.app.enabled=True
        self.app.applications=SimpleNamespace(notice='')
        self.app.engine.step(Frame(),0)

    def test_focus_boundary_releases_inputs_without_disabling_productivity(self):
        self.app.engine.step(Frame(r2=.8,click=True),.1)
        self.app.output.foreground_allowed.return_value=False
        self.assertFalse(self.app.input_allowed())
        self.assertTrue(self.app.enabled)
        self.assertFalse(self.app.engine.held_keys)
        self.assertIsNone(self.app.engine.held_mouse)
        self.app.output.foreground_allowed.return_value=True
        self.assertTrue(self.app.input_allowed())
        before=len(self.events)
        self.app.engine.step(Frame(cross=True),.2)
        self.assertEqual(len(self.events),before)
        self.app.engine.step(Frame(),.3)
        self.app.engine.step(Frame(cross=True),.4)
        self.assertIn(('key','ENTER',True),self.events)

    def test_rejected_keyups_remain_owned_and_retry_when_focus_returns(self):
        self.app.engine.step(Frame(r2=.8,click=True),.1)
        def blocked(*event):
            raise OSError('UIPI')
        self.app.engine.emit=blocked
        self.app.output.foreground_allowed.return_value=False
        self.assertFalse(self.app.input_allowed())
        self.assertEqual(self.app.engine.held_keys,{'CTRL','WIN'})
        self.assertEqual(self.app.engine.held_mouse,'LEFT')
        self.assertFalse(self.app.engine.armed)
        self.app.engine.emit=lambda *event:self.events.append(event)
        self.app.output.foreground_allowed.return_value=True
        self.assertTrue(self.app.input_allowed())
        self.assertFalse(self.app.engine.held_keys)
        self.assertIsNone(self.app.engine.held_mouse)
        self.assertFalse(self.app.access_blocked)

    def test_disconnect_over_protected_window_retries_without_reconnection(self):
        self.app.engine.step(Frame(r2=.8,click=True),.1)
        self.app.engine.emit=Mock(side_effect=OSError('UIPI'))
        self.app.output.foreground_allowed.return_value=False
        self.assertIn('paused',self.app.process_frame(None,.2))
        self.assertTrue(self.app.enabled)
        self.assertEqual(self.app.engine.held_keys,{'CTRL','WIN'})
        self.app.engine.emit=lambda *event:self.events.append(event)
        self.app.output.foreground_allowed.return_value=True
        self.assertIn('Pair',self.app.process_frame(None,.3))
        self.assertFalse(self.app.engine.held_keys)
        self.assertIsNone(self.app.engine.held_mouse)

    def test_buttons_pressed_during_pause_are_not_replayed_on_return(self):
        self.app.output.foreground_allowed.return_value=False
        self.app.process_frame(Frame(cross=True),.1)
        self.app.output.foreground_allowed.return_value=True
        self.app.process_frame(Frame(cross=True),.2)
        self.assertEqual(self.events,[])
        self.app.process_frame(Frame(),.3)
        self.app.process_frame(Frame(cross=True),.4)
        self.assertEqual(self.events,[('key','ENTER',True),('key','ENTER',False)])

    def test_permission_race_during_input_keeps_polling_without_disabling(self):
        app=self.app
        for name,value in (('threshold',65),('gain',1600),('scroll',16),('tap',True),
                           ('natural_scroll',True),('pinch',True),('pinch_sensitivity',100)):
            setattr(app,name,SimpleNamespace(get=lambda value=value:value))
        app.chat_cancel=Mock()
        app.root=Mock()
        app.root.after.return_value='next-poll'
        app.diagnostics=Mock()
        app.status=Mock()
        app.sdl=SimpleNamespace(pad=123,poll=lambda:Frame(cross=True),status=lambda:'connected')
        app.output.foreground_allowed.side_effect=[True,False]
        app.engine.emit=Mock(side_effect=OSError('focus changed during SendInput'))
        app.disable=Mock()
        app.tick()
        self.assertTrue(app.access_blocked)
        self.assertTrue(app.enabled)
        self.assertEqual(app.tick_id,'next-poll')
        app.disable.assert_not_called()


class TestAdministratorLaunch(unittest.TestCase):
    def test_uses_normal_windows_runas_consent_with_quoted_paths(self):
        shell=Mock()
        shell.ShellExecuteW.return_value=42
        with patch('rosense.platform.windows.access.C.WinDLL',create=True,return_value=shell),patch('rosense.platform.windows.access.Path.is_file',return_value=False):
            request_administrator()
        args=shell.ShellExecuteW.call_args.args
        self.assertEqual(args[1],'runas')
        self.assertEqual(Path(args[4]),Path(__file__).resolve().parent.parent)
        self.assertIn('app.py',args[3])

    def test_cancelled_elevation_does_not_fall_back_to_an_ineffective_launch(self):
        shell=Mock()
        shell.ShellExecuteW.return_value=5
        with patch('rosense.platform.windows.access.C.WinDLL',create=True,return_value=shell),self.assertRaisesRegex(OSError,'declined'):
            request_administrator()

    def run_main(self, arguments, already_running=0):
        kernel=Mock()
        kernel.CreateMutexW.return_value=123
        def launch():
            # The elevated child must never race the parent's instance lock.
            kernel.CloseHandle.assert_called_once_with(123)
        with patch('rosense.app.configure_diagnostics'),patch('rosense.app.sys.platform','win32'),patch('rosense.app.sys.argv',arguments),patch('rosense.app.ctypes.WinDLL',create=True,return_value=kernel),patch('rosense.app.ctypes.get_last_error',create=True,return_value=already_running),patch('rosense.platform.windows.access.is_elevated',return_value=False),patch('rosense.platform.windows.access.request_administrator',side_effect=launch) as elevate,patch('rosense.app.run_window') as window:
            if already_running:
                with self.assertRaisesRegex(SystemExit,'already running'):
                    app_module.main()
            else:
                app_module.main()
        return kernel,elevate,window

    def test_default_entry_releases_instance_lock_before_requesting_elevation(self):
        kernel,elevate,window=self.run_main(['app.py'])
        elevate.assert_called_once()
        window.assert_not_called()
        kernel.CloseHandle.assert_called_once_with(123)

    def test_standard_entry_does_not_request_elevation(self):
        kernel,elevate,window=self.run_main(['app.py','--standard'])
        elevate.assert_not_called()
        window.assert_called_once()
        kernel.CloseHandle.assert_called_once_with(123)

    def test_existing_instance_never_launches_an_elevated_duplicate(self):
        kernel,elevate,window=self.run_main(['app.py'],183)
        elevate.assert_not_called()
        window.assert_not_called()
        kernel.CloseHandle.assert_called_once_with(123)


@unittest.skipUnless(sys.platform == 'win32', 'Windows Task Scheduler definition check')
class TestStartupPreview(unittest.TestCase):
    def test_interactive_highest_task_plan_builds_without_registration(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            shutil.copyfile(Path(__file__).resolve().parent.parent/'Startup.ps1',root/'Startup.ps1')
            (root/'.python-path').write_text(sys.executable,encoding='utf-8')
            result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass',
                                   '-File',str(root/'Startup.ps1'),'-Action','Preview'],
                                  capture_output=True,encoding='utf-8',check=True,timeout=20)
            plan=json.loads(result.stdout)
            expected=Path(sys.executable).with_name('pythonw.exe')
            self.assertEqual(Path(plan['Execute']),expected if expected.exists() else Path(sys.executable))
            self.assertEqual(plan['RunLevel'],'Highest')
            self.assertEqual(plan['LogonType'],'Interactive')
            self.assertFalse(plan['StartsRemapping'])
            self.assertFalse(plan['RestartsAfterExit'])
            file=root/'plan.json'
            file.write_text(result.stdout,encoding='utf-8')
            env=dict(os.environ,ROSENSE_TASK_PREVIEW=str(file))
            # Construct native CIM objects only. Never register, run or remove a task.
            command="""
$ErrorActionPreference='Stop'
$rosensePlan=Get-Content -LiteralPath $env:ROSENSE_TASK_PREVIEW -Encoding UTF8 | ConvertFrom-Json
$rosenseAction=New-ScheduledTaskAction -Execute $rosensePlan.Execute -Argument $rosensePlan.Arguments -WorkingDirectory $rosensePlan.WorkingDirectory
$rosenseTrigger=New-ScheduledTaskTrigger -AtLogOn -User $rosensePlan.User
$rosensePrincipal=New-ScheduledTaskPrincipal -UserId $rosensePlan.User -LogonType Interactive -RunLevel Highest
$rosenseSettings=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$rosenseDefinition=New-ScheduledTask -Action $rosenseAction -Trigger $rosenseTrigger -Principal $rosensePrincipal -Settings $rosenseSettings
if ($rosenseDefinition.Settings.ExecutionTimeLimit -ne 'PT0S') { throw 'Unexpected execution limit' }
Write-Output 'PASS'
"""
            result=subprocess.run(['powershell.exe','-NoProfile','-Command',command],env=env,
                                  capture_output=True,text=True,check=True,timeout=20)
            self.assertEqual(result.stdout.strip(),'PASS')

if __name__=='__main__':
    unittest.main()
