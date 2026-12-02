<p align="center"><img src="docs/images/hero.svg" alt="RoSense — Your desktop. On a controller." width="1280"></p>

# Your Mac. Your controller. A different kind of flow.

**Lean back and keep creating.** Turn your DualSense into a desktop remote: move the pointer, scroll through ideas, switch apps, dictate prompts and speak simple commands. Scroll up/down or sideways with the left stick. Give vibe coding a little of that gamepad feeling.

**Mac · EARLY BETA.** Roughly tested so far; bugs and incomplete behaviors are expected. We need more MacBook, macOS and controller testing. [Known issues](docs/KNOWN_ISSUES.md).

[Every button](README.md#your-controller-cheat-sheet) · [Try dictation and commands](README.md#try-it-vibe-code-from-your-controller) · [Full manual](docs/USER_GUIDE.md) · [Feedback](https://github.com/VaspariRohith/Rosense-Mac/issues)

[Why I built RoSense: from a voice remote idea to a PlayStation-powered desktop remote](README.md#why-i-built-rosense).

## A two-button voice workflow

| Want to… | Do this |
| :--- | :--- |
| Write a prompt or message | Focus the text field → **hold R2** → speak → release. |
| Open an app or search | **Double-tap L2** → wait for Listening → say a command → **press L2 once**. |
| Switch apps | Hold **Create**, then release on the app you want. |
| Copy / paste | **Square** copies; **Triangle** pastes. |

**Try it:** double-tap L2 and say **“Open TextEdit”**, then press L2 once. When TextEdit is focused, hold R2 and dictate **“Three ideas for my next project.”** Release R2 to see your words appear. Voice uses Wispr Flow or a separately configured compatible provider.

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

4. Setup downloads/verifies the official universal SDL 3.4.20 framework, installs requirements and runs tests. Optional controller skins download during setup.
5. Grant Accessibility to the launching Terminal/Python under **System Settings → Privacy & Security → Accessibility**. Restart afterward. Some app operations may also request Automation permission for System Events. If macOS requests controller access, approve it.
6. Pair DualSense over Bluetooth (hold Create + PS until flashing), unplug USB and click **Enable productivity mode**. Release controls/lift fingers to arm.
7. Match Wispr Flow's normal hold-to-talk shortcut to **Control+Option** by default. Command capture has its own matching shortcut under Commands → Open command panel → Settings. Stop external hands-free before commands or exit.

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

*Current Windows interface with the Chroma Pearl skin. Mac shares the design, uses Mac shortcuts and is marked BETA.*

The [manual's interface tour](docs/USER_GUIDE.md#interface-tour) explains the controller card, model/finish selectors, dictation preferences, pointer settings and command panel.

## Feedback and updates

Please share issues and successes with the Mac model/chip, macOS version, Python version, controller/model, connection type and exact reproduction steps. Do not upload private transcripts or account data. [Contribution/feedback guide](docs/CONTRIBUTING.md).

For a clean Git clone, run `bash Update.command`, rerun setup if dependencies changed, then restart. If you downloaded a ZIP, use a fresh source download and copy over only your deliberate local preferences. The repositories synchronize pushed source periodically, not running applications or local uncommitted changes. Follow [manual update instructions](docs/USER_GUIDE.md#update-or-remove-rosense).

Original source is [MIT](LICENSE); SDL, other dependencies and optional third-party artwork retain their own licenses. [Artwork attribution](docs/ARTWORK.md).
