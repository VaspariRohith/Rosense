"""Integration boundaries affected by the package reorganization; no desktop input."""
import importlib
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from rosense.commands.mode import CommandMode
from rosense.paths import ASSETS, PROJECT_ROOT, WINDOWS_SCRIPTS
from rosense.services.chat_cancel import ChatCancel


class TestPackageLaunches(unittest.TestCase):
    def test_helper_module_cli_imports_without_opening_a_window(self):
        result = subprocess.run([sys.executable, '-m', 'rosense.commands.helper', '--help'],
                                cwd=PROJECT_ROOT, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', errors='replace'))
        self.assertIn(b'--port', result.stdout)

    def test_standard_helper_launch_uses_module_and_installation_directory(self):
        mode = CommandMode(Mock(), Mock())
        try:
            with patch('rosense.commands.mode.sys.platform', 'darwin'), patch('rosense.commands.mode.subprocess.Popen') as launch:
                mode.launch()
            args = launch.call_args.args[0]
            self.assertEqual(args[1:3], ['-m', 'rosense.commands.helper'])
            self.assertEqual(launch.call_args.kwargs['cwd'], PROJECT_ROOT)
            self.assertEqual(int(args[4]), mode.listener.getsockname()[1])
        finally:
            mode.launcher = None
            mode.close()

    def test_elevated_helper_bridge_receives_correct_port_and_working_directory(self):
        mode = CommandMode(Mock(), Mock())
        try:
            with patch('rosense.commands.mode.sys.platform', 'win32'), patch('rosense.commands.mode.Path.exists', return_value=False), patch('rosense.platform.windows.access.is_elevated', return_value=True), patch('rosense.commands.mode.subprocess.Popen') as launch, patch('rosense.commands.mode.subprocess.CREATE_NO_WINDOW', 0, create=True):
                mode.launch()
            args = launch.call_args.args[0]
            self.assertEqual(args[args.index('-File')+1], str(WINDOWS_SCRIPTS/'Launch-CommandHelper.ps1'))
            self.assertEqual(args[args.index('-Port')+1], str(mode.listener.getsockname()[1]))
            self.assertEqual(args[args.index('-ProjectRoot')+1], str(PROJECT_ROOT))
        finally:
            mode.launcher = None
            mode.close()

    def test_mac_cancel_worker_uses_package_module(self):
        apps = Mock(); apps.capture_window.return_value = 123
        cancel = ChatCancel(apps)
        with patch('rosense.services.chat_cancel.sys.platform', 'darwin'), patch('rosense.services.chat_cancel.subprocess.Popen') as launch:
            cancel.request()
        self.assertEqual(launch.call_args.args[0][1:3], ['-m', 'rosense.services.chat_cancel'])
        self.assertEqual(launch.call_args.kwargs['cwd'], PROJECT_ROOT)

    def test_local_preferences_keep_their_existing_root_locations(self):
        for module in ('rosense.commands.parser', 'rosense.dictation.settings', 'rosense.platform.windows.apps'):
            self.assertEqual(importlib.import_module(module).CONFIG.parent, PROJECT_ROOT)
        self.assertTrue((ASSETS/'controller-32.png').is_file())
        self.assertTrue((PROJECT_ROOT/'app.py').is_file())
