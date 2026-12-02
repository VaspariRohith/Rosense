"""Regression coverage for selecting the desktop slice in SDL's multi-platform DMG."""
from pathlib import Path
import tempfile
import unittest

from setup_macos import find_macos_framework


class TestMacSetup(unittest.TestCase):
    def test_selects_universal_macos_among_multiple_platform_frameworks(self):
        with tempfile.TemporaryDirectory() as directory:
            mount = Path(directory)
            for platform in ('ios-arm64', 'ios-arm64_x86_64-simulator', 'tvos-arm64', 'macos-arm64_x86_64'):
                framework = mount / 'SDL3.xcframework' / platform / 'SDL3.framework'
                framework.mkdir(parents=True)
                (framework / 'SDL3').write_bytes(b'fixture')
            selected = find_macos_framework(mount)
            self.assertEqual(selected, mount / 'SDL3.xcframework/macos-arm64_x86_64/SDL3.framework')

    def test_rejects_missing_macos_binary_even_when_other_frameworks_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            mount = Path(directory)
            ios = mount / 'SDL3.xcframework/ios-arm64/SDL3.framework'
            ios.mkdir(parents=True)
            (ios / 'SDL3').write_bytes(b'fixture')
            with self.assertRaisesRegex(RuntimeError, 'missing its universal macOS framework'):
                find_macos_framework(mount)
