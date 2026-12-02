# RoSense for Mac — EARLY BETA

> **Existing Git checkout?** Repository history was cleaned for privacy. Clone
> into a new folder instead of merging an old checkout; preserve local settings
> privately first. [Cleanup and update instructions](docs/PRIVACY_AND_SECURITY.md#history-cleanup-and-existing-clones).

**This version has only been tested roughly. It has bugs and incomplete behaviors, and needs much more testing before it can be considered reliable.**

The author is sharing it for community/Reddit feedback so it can improve across Mac models and macOS versions. Windows behavior and automated CI results must not be taken as proof that a feature works on a MacBook. Report what you tried, including things that do work.

RoSense uses the same controller engine and source as the Windows version, with Mac input and application adapters. Apple silicon and Intel support is prepared through the official universal SDL framework; real-device coverage is limited. **Surfshark connection automation is not supported on Mac.**

[Full user manual](docs/USER_GUIDE.md) · [Controller map](docs/USER_GUIDE.md#every-controller-button) · [Command reference](docs/USER_GUIDE.md#voice-command-reference) · [Report feedback](docs/CONTRIBUTING.md)

## Install and start

1. Download/extract the complete source or clone this repository into a writable folder.
2. Install 64-bit Python 3.12+ with Tcl/Tk. The python.org macOS installer includes Tk; Homebrew users need the matching python-tk package.
3. Open Terminal in the project folder. An isolated environment is recommended:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   bash Setup.command
   bash Launch.command
   ```

4. Setup downloads/verifies the official universal SDL 3.4.20 framework, installs requirements and runs tests. Optional artwork may download; the built-in illustration works without those images.
5. Grant Accessibility to the launching Terminal/Python under **System Settings → Privacy & Security → Accessibility**. Restart afterward. Some app operations may also request Automation permission for System Events. If macOS requests controller access, approve it.
6. Pair DualSense over Bluetooth (hold Create + PS until flashing), unplug USB and click **Enable productivity mode**. Release controls/lift fingers to arm.
7. Match Wispr Flow's normal hold-to-talk shortcut to **Control+Option** by default. Command capture has its own matching shortcut under Commands → Settings. Stop external hands-free before commands or exit.

If using a different Python environment later, rerun setup from that environment. RoSense's `.python-path.macos` points to the interpreter chosen during setup. Python/Tk and macOS permissions are prerequisites; there is no signed Mac app bundle/installer yet.

## Mac mappings and differences

| Control | Mac behavior |
| --- | --- |
| R2 | Configured dictation shortcut; default Control+Option. Native hands-free depends on the provider and needs testing. |
| L2 double-tap | Command capture; wait for Listening, speak, then press L2 once to finish. |
| Create | Command+Tab through running **applications**, rather than individual windows. Hold to cycle, release to choose. |
| Square / Triangle | Command+C / Command+V. |
| L3 | Cancel; best-effort accessible ChatGPT Stop action when available. Not a universal stop for every AI app. |
| R3 | Clipboard region screenshot shortcut; wait for crosshair, R3 for first corner, move pointer, R3 to finish. Needs Mac testing. |
| D-pad Left | Finder. |
| D-pad Right | One press: Command+M. Three quick presses: Command+Q, requesting app quit. Save prompts still apply. |
| Pinch | Command+Plus/Minus application zoom, not native continuous trackpad magnification. |
| Notepad voice commands | Map to TextEdit. New window uses Option+Command+N; new tab uses the English File → New Tab menu when exposed. |
| PS / Options / mute / Edge extras | No new RoSense assignments. Other apps/system software can still use them. |

The rest of the [button map](docs/USER_GUIDE.md#every-controller-button) applies. The command vocabulary is shared, but native launch/focus, permissions, menu language and application shortcuts can differ. TextEdit's New Tab currently needs an English menu. Window-specific targeting on Mac is less mature than Windows and should be tested with multiple windows.

## What still needs testing

- First installation on Apple silicon and Intel, Python/Tk combinations and macOS versions.
- Bluetooth/USB input, Edge controls, natural touchpad scrolling, clicks/drags and pinch.
- Wispr hold/hands-free, private command-buffer delivery and late-text cancellation.
- Application launching/focus, browser history/search/new tabs, TextEdit and Office commands.
- ChatGPT Stop controls, screenshot clipboard capture, multiple monitors and Retina scaling.
- Cleanup on disconnect, disable/close, permission changes and return to gaming.

These are test areas, not a claim that each is broken or verified. The author's rough testing is preliminary; **expect bugs**. Use a harmless document first and check the target application's actual result. Stop external dictation before closing RoSense. External provider processing and forced termination can bypass normal cleanup safeguards.

## Interface preview

![Shared RoSense dashboard design, captured on Windows](docs/images/dashboard.png)

*Windows capture of the shared interface using the built-in illustration, not a screenshot or validation of the Mac app. Mac labels/shortcuts differ and the running Mac UI is marked BETA.*

The [manual's interface tour](docs/USER_GUIDE.md#interface-tour) explains the controller card, model/finish selectors, dictation preferences, pointer settings and command panel.

## Feedback and updates

Please share issues and successes with the Mac model/chip, macOS version, Python version, controller/model, connection type and exact reproduction steps. Do not upload private transcripts or account data. [Contribution/feedback guide](docs/CONTRIBUTING.md).

For a clean Git clone, run `bash Update.command`, rerun setup if dependencies changed, then restart. If you downloaded a ZIP, use a fresh source download and copy over only your deliberate local preferences. The repositories synchronize pushed source periodically, not running applications or local uncommitted changes. Follow [manual update instructions](docs/USER_GUIDE.md#update-or-remove-rosense).

Original source is [MIT](LICENSE); SDL, other dependencies and optional third-party artwork retain their own licenses. [Artwork attribution](docs/ARTWORK.md).
