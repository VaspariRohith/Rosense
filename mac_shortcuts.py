"""Activate installed Mac applications, falling back to web apps when absent."""
from pathlib import Path
import subprocess
from time import monotonic


class MacApplications:
    def __init__(self, settings):
        self.targets = settings['applications']
        self.last_launch = {}
        self.notice = ''

    def activate(self, name):
        target = self.targets.get(name, {}).get('target')
        if not target:
            return
        now = monotonic()
        if now - self.last_launch.get(name, -10) < 1:
            return
        self.last_launch[name] = now
        if '://' in target or target.startswith('mailto:'):
            command = ['open', target]
        else:
            roots = (Path('/Applications'), Path.home() / 'Applications',
                     Path('/System/Library/CoreServices'))
            installed = next((root / (target + '.app') for root in roots
                              if (root / (target + '.app')).exists()), None)
            fallback = {'chatgpt': 'https://chatgpt.com', 'claude': 'https://claude.ai',
                        'outlook': 'https://outlook.office.com'}
            if installed:
                command = ['open', '-a', str(installed)]
            elif name in fallback:
                command = ['open', fallback[name]]
            else:
                command = ['open', '-a', target]
        subprocess.Popen(command)
        self.notice = f'{name}: activation requested'
