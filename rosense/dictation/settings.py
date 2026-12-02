"""Local per-provider preferences and strict shortcut validation."""
from dataclasses import dataclass
from rosense.paths import PROJECT_ROOT

import json
from pathlib import Path
import sys
from rosense.core.keycodes import WINDOWS_KEYS, MAC_KEYS

CONFIG = (PROJECT_ROOT / ('dictation_settings.macos.json' if sys.platform == 'darwin'
                                 else 'dictation_settings.json'))
PROVIDERS = {'wispr':'Wispr Flow', 'custom':'Custom application'}


def defaults(platform=None):
    mac = (platform or sys.platform) == 'darwin'
    def profile(shortcut, hands_free):
        return {'activation':'hold', 'shortcut':shortcut, 'hands_free':hands_free,
                'hands_free_action':'primary', 'hands_free_shortcut':''}
    return {'provider':'wispr', 'r2_activation':65, 'profiles':{
        'wispr':profile('CTRL+ALT' if mac else 'CTRL+WIN', True),
        'custom':profile('', False),
    }}


def load_preferences(path=None, platform=None):
    result = defaults(platform)
    try:
        saved = json.loads((path or CONFIG).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return result
    if not isinstance(saved,dict):
        return result
    provider = saved.get('provider')
    if isinstance(provider,str) and provider in PROVIDERS:
        result['provider'] = provider
    threshold = saved.get('r2_activation')
    if type(threshold) in (int,float) and 35 <= threshold <= 95:
        result['r2_activation'] = threshold
    profiles = saved.get('profiles',{})
    if not isinstance(profiles,dict):
        return result
    for name, profile in result['profiles'].items():
        previous = profiles.get(name,{})
        if not isinstance(previous,dict):
            continue
        for field in ('shortcut','hands_free_shortcut'):
            if isinstance(previous.get(field),str):
                profile[field] = previous[field]
        if previous.get('activation') in ('hold','toggle'):
            profile['activation'] = previous['activation']
        if type(previous.get('hands_free')) is bool:
            profile['hands_free'] = previous['hands_free']
        if previous.get('hands_free_action') in ('primary','separate'):
            profile['hands_free_action'] = previous['hands_free_action']
    return result


def save_preferences(preferences, path=None):
    path = path or CONFIG
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(preferences,indent=2),encoding='utf-8')
    temporary.replace(path)


def parse_shortcut(text, platform=None):
    mac = (platform or sys.platform) == 'darwin'
    available = MAC_KEYS if mac else WINDOWS_KEYS
    text = ''.join(text.upper().split())
    if not text:
        raise ValueError('Enter the keyboard shortcut configured in your dictation application.')
    if text == '+':
        text = 'PLUS'
    elif text.endswith('++'):
        text = text[:-1]+'PLUS'
    aliases = {'CONTROL':'CTRL', 'OPTION':'ALT', 'COMMAND':'CMD', 'WINDOWS':'WIN',
               'META':'CMD' if mac else 'WIN', 'RETURN':'ENTER', 'ESCAPE':'ESC',
               'DEL':'DELETE', 'PGUP':'PAGEUP', 'PGDN':'PAGEDOWN'}
    parts = [aliases.get(key,key) for key in text.split('+')]
    if not all(parts) or len(set(parts)) != len(parts):
        raise ValueError('Use a shortcut such as Ctrl+Alt+Space or F8, without duplicate keys.')
    if 'PLUS' in parts:
        parts.remove('PLUS')
        if 'SHIFT' not in parts:
            parts.append('SHIFT')
        parts.append('=')
    for key in parts:
        if key not in available:
            raise ValueError(f'Unsupported shortcut key on this platform: {key}')
    modifiers = ('CTRL','ALT','SHIFT','WIN','CMD','FN')
    ordinary = [key for key in parts if key not in modifiers]
    if len(ordinary)>1:
        raise ValueError('A shortcut can contain modifiers and one ordinary key.')
    return tuple(key for key in modifiers if key in parts)+tuple(ordinary)


@dataclass(frozen=True)
class RuntimeDictation:
    activation: str
    shortcut: tuple
    hands_free: bool
    hands_free_action: str
    hands_free_shortcut: tuple


def compile_profile(profile, platform=None):
    activation = profile['activation']
    if activation not in ('hold','toggle'):
        raise ValueError('Choose a dictation activation method.')
    shortcut = parse_shortcut(profile['shortcut'],platform)
    hands_free = activation == 'hold' and profile['hands_free'] is True
    action = profile['hands_free_action'] if hands_free else 'primary'
    if action not in ('primary','separate'):
        raise ValueError('Choose how to activate hands-free dictation.')
    separate = ()
    if hands_free and action == 'separate':
        separate = parse_shortcut(profile['hands_free_shortcut'],platform)
        if separate == shortcut:
            raise ValueError('Use a different hands-free shortcut or choose double-press primary shortcut.')
    return RuntimeDictation(activation,shortcut,hands_free,action,separate)
