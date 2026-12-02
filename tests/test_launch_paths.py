"""Exercise batch path decoding without starting RoSense or opening SDL."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class TestWindowsLaunchPaths(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'win32','Windows batch launchers')
    def test_unicode_interpreter_path_in_both_launchers(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'RoSense test Ω'
            root.mkdir()
            shim=root/'Python path é'
            shim.mkdir()
            target=shim/'interpreter.cmd'
            target.write_text('@echo off\necho %* > "%~dp0ran.txt"\nexit /b 0\n',encoding='utf-8')
            (root/'.python-path').write_text(str(target)+'\n',encoding='utf-8')
            (root/'SDL3.dll').write_bytes(b'not loaded by this test')
            for name,expected in (('Launch.bat','app.py'),('Launch-Standard.bat','app.py --standard')):
                with self.subTest(launcher=name):
                    shutil.copyfile(Path(__file__).resolve().parents[1]/name,root/name)
                    result=subprocess.run(['cmd.exe','/d','/c',name],cwd=root,
                        stdin=subprocess.DEVNULL,capture_output=True,timeout=10,
                        creationflags=subprocess.CREATE_NO_WINDOW)
                    self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                    marker=shim/'ran.txt'
                    self.assertEqual(marker.read_text().strip(),expected)
                    marker.unlink()
