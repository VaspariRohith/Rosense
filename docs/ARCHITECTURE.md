# Source architecture

RoSense is a shared Python package for Windows and Mac beta. The root `app.py`
is a compatibility entry point; `python -m rosense` is the package entry point.
Neither entry opens controller access until productivity mode is enabled.

| Package | Responsibility |
| --- | --- |
| `rosense.core` | Pure controller state machine, input ownership, gestures, neutral gating, key codes. |
| `rosense.controller` | SDL gamepad reports, model/finish catalog, artwork and controller rendering. |
| `rosense.dictation` | Per-provider preferences and shortcut/activation validation. |
| `rosense.commands` | Defined command vocabulary, private transcription helper, transport, lifecycle and desktop actions. Surfshark remains experimental. |
| `rosense.platform.windows` | Windows SendInput, integrity/elevation boundaries, native app discovery and activation. |
| `rosense.platform.macos` | Mac input and app activation. Early beta. |
| `rosense.services` | Bounded ChatGPT stop helper and local rotating diagnostics. |
| `rosense.ui` | Dashboard, preferences controls and controller-button guide. |
| `rosense.paths` | Absolute package/resource and installation-root locations. |

`rosense.app` composes these adapters and drives Tk polling. The normal-permission
command helper launches with `python -m rosense.commands.helper`; Mac chat stop
uses `python -m rosense.services.chat_cancel`. The Windows integrity bridge and
accessibility script live in `scripts/windows`. Original icons live inside
`rosense/assets`; product artwork is an optional local ignored download.

All local configuration filenames retain their existing root locations.
Moving modules does not move/reset existing dictation profiles, aliases, skins,
Python markers, runtime libraries or startup tasks. Imports use package-qualified
names; no application module depends on the caller's working directory.

Development from the installation/repository root:

```text
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python tools/check_publication.py --history
python -m rosense --standard
```

The publication check expects Git on PATH (or use its `--git` argument). Native
Windows/macOS bootstrap CI and package/helper launch tests verify the boundaries
affected by reorganizing files. Real controller/MacBook behavior still needs
manual testing; see the [manual](USER_GUIDE.md).
