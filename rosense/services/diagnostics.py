"""Bounded local diagnostics: state/ownership and errors, never clipboard text."""
from rosense.paths import PROJECT_ROOT

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

log = logging.getLogger('rosense')
log.addHandler(logging.NullHandler())


def configure():
    directory = PROJECT_ROOT / '.runtime'
    directory.mkdir(exist_ok=True)
    handler = RotatingFileHandler(directory / 'rosense.log', maxBytes=256_000,
                                  backupCount=2, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    log.setLevel(logging.INFO)
    log.addHandler(handler)
    log.info('RoSense started')


def state(engine, connected):
    # Diagnostics must never prevent the emergency cleanup path from running.
    keys = getattr(engine, 'held_keys', ())
    return (connected, getattr(engine, 'armed', False), getattr(engine, 'mode', 'unknown'),
            len(keys) if isinstance(keys, (set, tuple, list)) else None, getattr(engine, 'held_mouse', None),
            getattr(engine, 'mouse_owner', None), getattr(engine, 'trigger_blocked', False))
