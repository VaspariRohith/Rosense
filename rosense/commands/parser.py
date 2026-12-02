"""Small deterministic command vocabulary. Transcripts are data, never code."""
from dataclasses import dataclass
from rosense.paths import PROJECT_ROOT

import json
from pathlib import Path
import re
import sys
import unicodedata

CONFIG = (PROJECT_ROOT / ('command_settings.macos.json' if sys.platform == 'darwin'
                                 else 'command_settings.json'))


class CommandError(ValueError):
    pass


def normal(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


@dataclass(frozen=True)
class Command:
    action: str
    argument: str = ''
    app: str = ''


def parse(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        raise CommandError('Say one short command, such as “Open Notepad”.')
    text = ' '.join(unicodedata.normalize('NFKC', text).strip().split())
    text = re.sub(r'^please\s+', '', text, flags=re.I).rstrip('.!? ')
    def match(pattern):
        return re.fullmatch(pattern, text, re.I)
    editor = r'(notepad|note pad|textedit|text edit)'
    # App-qualified operations must be parsed before the generic launch fallback.
    qualified = match(r'(?:(?:open|create|make|start)(?: me)? )?(?:a )?new (tab|window) (?:in|for|of) (?:the )?'+editor+r'(?: app)?')
    if qualified:
        return Command('new_'+qualified[1].lower(), app=normal(qualified[2]).replace(' ', ''))
    qualified = match(r'(?:open|create|make|start) '+editor+r' (?:in|and (?:open|create|make)) (?:a )?new (tab|window)')
    if not qualified:
        qualified = match(editor+r' (?:open )?(?:a )?new (tab|window)')
    if qualified:
        return Command('new_'+qualified[2].lower(), app=normal(qualified[1]).replace(' ', ''))
    qualified = match(r'(?:(?:open|create|make|start) (?:a )?)?new '+editor+r' (tab|window)')
    if qualified:
        return Command('new_'+qualified[2].lower(), app=normal(qualified[1]).replace(' ', ''))
    if match(r'(?:open|create|make|start|new)(?: me)? (?:a )?(?:new )?word document'):
        return Command('new_document', app='word')
    if match(r'(?:open|create|make|start|new)(?: me)? (?:a |an )?(?:new )?excel (?:sheet|spreadsheet|workbook)'):
        return Command('new_document', app='excel')
    history = match(r'(?:open|launch|start) (edge|chrome|firefox|brave|safari|(?:my |the )?browser) and (?:go to|open|show) (?:the )?history(?: tab)?')
    if history:
        return Command('history', app=normal(history[1]).replace('my ', '').replace('the ', ''))
    if match(r'(?:open|show)(?: me)? (?:the |my |browser )?history(?: tab)?'):
        return Command('history', app='browser')
    tab = match(r'(?:(?:open|create|make) (?:a )?)?new (tab|window)( in (?:the )?(?:(?:same|current|existing) )?(?:browser|window))?')
    if tab:
        return Command('new_'+tab[1].lower(), app='browser' if tab[2] else 'current')
    if match(r'(?:duplicate|copy) (?:the |this |current )?tab'):
        return Command('duplicate_tab', app='browser')
    search = match(r'(?:search(?: (?:the )?web)?(?: for)?|look up) (.+)')
    if search:
        return Command('search', search[1], 'browser')
    if match(r'(?:connect(?: to)? surfshark(?: vpn)?|surfshark(?: vpn)? (?:connect|quick[- ]?connect)|quick[- ]?connect(?: (?:to|using))? surfshark)'):
        return Command('vpn_quick_connect', app='surfshark')
    vpn = match(r'(?:connect(?: me)?(?: to)?|switch(?: to)?) (.+?) (?:on|in|using) surfshark')
    if not vpn:
        vpn = match(r'surfshark(?: vpn)?(?:,)? connect(?: to)? (.+)')
    if not vpn:
        vpn = match(r'(?:open|launch|start) surfshark and connect(?: to)? (.+)')
    if not vpn:
        # Surfshark is currently the only supported VPN provider. Recognize the
        # short location command instead of requiring an unspoken app suffix.
        vpn = match(r'(?:connect(?: me)?|switch) to (.+)')
    if vpn:
        return Command('vpn_connect', vpn[1], 'surfshark')
    if match(r'(?:disconnect(?: from)? surfshark(?: vpn)?|surfshark disconnect|disconnect vpn)'):
        return Command('vpn_disconnect', app='surfshark')
    file = match(r'open (?:the )?(?:file|document|spreadsheet) (.+)')
    if file:
        return Command('file', file[1])
    launch = match(r'(?:open|launch|start) (.+)')
    if launch:
        return Command('open', launch[1])
    raise CommandError('Command not supported. Try “Open Notepad”, “Search for …”, or “Open a new tab”.')


def load_preferences(path=CONFIG):
    result = {'shortcut': 'CTRL+ALT' if sys.platform == 'darwin' else 'CTRL+WIN',
              'browser': '', 'applications': {}, 'files': {}, 'vpn_locations': {}}
    try:
        saved = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return result
    if not isinstance(saved, dict):
        return result
    for key in ('shortcut', 'browser'):
        if isinstance(saved.get(key), str):
            result[key] = saved[key]
    for key in ('applications', 'files', 'vpn_locations'):
        if isinstance(saved.get(key), dict):
            result[key] = {normal(k): v for k, v in saved[key].items()
                           if isinstance(k, str) and isinstance(v, str) and k.strip() and v.strip()}
    return result


def save_preferences(settings, path=CONFIG):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(settings, indent=2), encoding='utf-8')
    temporary.replace(path)


@dataclass(frozen=True)
class Application:
    name: str
    target: str
    process: str = ''


ALIASES = {'edge': 'microsoft edge', 'chrome': 'google chrome', 'word': 'microsoft word',
           'excel': 'microsoft excel', 'outlook': 'outlook', 'file explorer': 'explorer',
           'windows explorer': 'explorer', 'vpn': 'surfshark',
           'note pad': 'notepad', 'text edit': 'textedit'}


class Catalogue:
    def __init__(self, discover, settings):
        self.discover = discover
        self.settings = settings
        self.entries = []

    def refresh(self):
        self.entries = list(self.discover())
        return len(self.entries)

    def resolve(self, name, refresh=True):
        key = normal(name)
        custom = self.settings['applications'].get(key)
        if custom:
            path = Path(custom).expanduser()
            if not path.exists() or path.suffix.lower() not in ('.exe', '.lnk', '.app'):
                raise CommandError('That application alias no longer points to an installed app or shortcut.')
            return Application(name, str(path))
        canonical = ALIASES.get(key, key)
        if sys.platform == 'darwin' and canonical == 'explorer':
            canonical = 'finder'
        if sys.platform == 'darwin' and canonical == 'notepad':
            canonical = 'textedit'
        found = [entry for entry in self.entries if normal(entry.name) in (key, canonical)]
        found = list({entry.target: entry for entry in found}.values())
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            raise CommandError('More than one application matches. Add a specific application alias in Command settings.')
        if refresh:
            self.refresh()  # Newly installed apps are discovered on a miss.
            return self.resolve(name, False)
        raise CommandError('Application not found. Refresh apps or add an application alias in Command settings.')


def describe(command):
    return {'open': 'Open or focus app', 'new_document': 'Create a blank document',
            'history': 'Show browser history', 'new_tab': 'Open a new tab',
            'new_window': 'Open a separate app window',
            'duplicate_tab': 'Duplicate the browser tab', 'search': 'Search in a new browser tab',
            'file': 'Open a saved file alias',
            'vpn_connect': '[Experimental] Connect Surfshark to a location',
            'vpn_disconnect': '[Experimental] Disconnect Surfshark',
            'vpn_quick_connect': '[Experimental] Surfshark Quick-connect'}[command.action]
