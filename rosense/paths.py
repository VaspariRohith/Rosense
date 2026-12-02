"""Shared locations, independent of the caller's working directory.

User settings, logs and downloaded runtimes stay in the installation root.
They are local data and excluded from Git.
"""
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
ASSETS = PACKAGE_ROOT / 'assets'
WINDOWS_SCRIPTS = PROJECT_ROOT / 'scripts' / 'windows'
