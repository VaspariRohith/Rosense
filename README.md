# RoSense

> **Existing Git checkout?** Repository history was cleaned for privacy. Clone
> into a new folder instead of merging an old checkout; preserve local settings
> privately first. [Cleanup and update instructions](docs/PRIVACY_AND_SECURITY.md#history-cleanup-and-existing-clones).

<p align="center"><img src="rosense/assets/controller-128.png" alt="RoSense controller icon" width="96" height="96"></p>

<p align="center"><a href="https://github.com/VaspariRohith/Rosense/actions/workflows/test.yml"><img src="https://github.com/VaspariRohith/Rosense/actions/workflows/test.yml/badge.svg" alt="Windows and macOS checks"></a> · MIT · Windows preview · Mac beta</p>

Use a DualSense or DualSense Edge as a desktop mouse, dictation remote and simple voice-command controller.

**Windows: community preview. macOS: early beta. Surfshark connection controls: experimental and currently unreliable.**

This is a personal, open-source project being shared for community and Reddit feedback. The core Windows workflow has been used by its author; this is not a finished, universally tested controller utility. The Mac version has only been tested roughly, has known rough edges, and needs much broader testing.

![RoSense dashboard with the built-in controller illustration](docs/images/dashboard.png)

*Actual RoSense UI captured in an isolated Windows preview, with input disabled and the built-in illustration. No desktop or personal data is shown. Optional controller skins change the artwork. This is not a Mac screenshot or evidence of hardware validation.*

## Start here

| Platform | Setup | Documentation |
| --- | --- | --- |
| Windows 11 x64 | Install 64-bit Python 3.12+ with Tk, extract the whole source, run `Setup.bat`, then `Launch-Standard.bat`. | [Complete user manual](docs/USER_GUIDE.md) |
| macOS — BETA | Install Python 3.12+ with Tk, then run `bash Setup.command` and `bash Launch.command`. Grant Accessibility when needed. | [Mac beta setup and limitations](README-Mac.md) |

Download the source with GitHub's **Code → Download ZIP**, or clone the repository. There is no signed standalone installer yet. Keep the folder writable. Setup downloads the pinned official SDL runtime, installs the Python requirements, checks the source, and attempts to cache optional controller artwork. A failed artwork download falls back to the built-in illustration.

For an isolated Python environment, see the [manual's setup section](docs/USER_GUIDE.md#install-and-start). `Launch.bat` requests administrator access for Task Manager/elevated windows; `Launch-Standard.bat` avoids that prompt and pauses over protected windows. Approve OS consent prompts yourself.

Pair the controller over Bluetooth, unplug USB for wireless testing, open RoSense and click **Enable productivity mode**. Release the sticks, triggers and buttons, and lift fingers from the touchpad. RoSense always starts disabled. Close it before gaming.

## What you can do

- Move the pointer with the touchpad or right stick; scroll with the left stick.
- Use touchpad taps, physical clicks, dragging, two-finger scrolling and stepped pinch zoom.
- Hold R2 for Wispr Flow dictation, or configure another compatible shortcut-based provider.
- Double-tap L2 to speak a desktop command; press L2 once to finish. R2 remains ordinary text dictation.
- Switch apps with Create, open/focus AI apps with L1/R1, and use face buttons for Enter, Backspace, Copy and Paste.
- Capture a screenshot region with R3 and paste it with Triangle.
- Choose a controller finish and see live button/stick/touch feedback. Finish selection is manual; physical shell color and LED RGB are not detected.

RoSense does not load another LLM or recognize speech itself. Voice commands use your dictation provider's transcription and a defined Python command vocabulary. Wispr Flow must be installed and configured separately; its service/account and microphone requirements still apply. The [manual](docs/USER_GUIDE.md) explains every button, tile, setting and command.

## Example: command, then dictation

1. Match the command shortcut in **Commands → Settings** to Wispr's normal hold-to-talk shortcut (Windows default: Ctrl+Win).
2. Double-tap L2, wait for **Listening**, say **“Open Notepad”**, then press L2 once.
3. After Notepad is focused, hold R2 and dictate your note; release R2 to finish.
4. To create another blank tab, use L2 with **“Open a new tab in Notepad.”** For a separate window, say **“Open Notepad in a new window.”**

Other implemented phrases include **“Open Edge and go to history,” “Open a new tab in the same browser,” “Search for electric cars,” “New Word document,” “New Excel workbook,”** and **“Open file budget”** after setting a file alias. These are supported command forms, not a promise that every app/version has been hardware-validated. See the [full command reference](docs/USER_GUIDE.md#voice-command-reference).

## Current status and known limitations

| Area | Status |
| --- | --- |
| Windows core navigation, dictation, app launches and browser commands | Author-tested workflow; wider hardware/app testing welcome. |
| Notepad tab/window and Office commands | Implemented with automated tests; app versions, dialogs and cold starts need manual verification. |
| Surfshark connection/disconnection | **Experimental / under development.** Launch and location search work in the author's test; connecting to Denver still fails. Quick-connect/disconnect are not verified. Use Surfshark manually and check its real connection state. |
| macOS | **Early beta, roughly tested.** Bugs and feature differences are expected. Needs more MacBook, OS, Accessibility and Bluetooth testing. |
| DualSense Edge extra buttons | Standard mappings/model artwork supported; back paddles, Fn buttons, PS, Options and mute have no RoSense assignments. Edge hardware needs more testing. |
| Bluetooth/game compatibility | SDL enhanced reports can affect other apps until the controller is powered off/reconnected. No universal game-compatibility guarantee. |
| Speech cancellation | Owned shortcuts are released and command sessions invalidated. RoSense cannot guarantee cancellation of text already processing inside an external dictation provider. |

The Surfshark commands are retained for experiments, clearly labeled in the command panel. **Do not rely on RoSense to establish a VPN connection.** Mac Surfshark connection automation is unsupported.

## Screenshots and help

- [Dashboard, Preferences and command-window walkthrough](docs/USER_GUIDE.md#interface-tour)
- [Full controller map](docs/USER_GUIDE.md#every-controller-button)
- [All voice commands and practical examples](docs/USER_GUIDE.md#voice-command-reference)
- [Manual acceptance tests](docs/COMMAND_TESTING.md)
- [Windows permissions and optional startup](docs/WINDOWS_ACCESS.md)
- [Dictation provider behavior](docs/DICTATION.md)
- [Command architecture and safeguards](docs/COMMAND_MODE.md)

## Feedback and contributing

Please try the beta with a harmless document first. Open a GitHub issue with your OS version, controller model, USB/Bluetooth connection, exact command/button sequence, expected result and actual result. Mention whether the typed-command preview works. Don't include sensitive dictation, account details or unredacted screenshots/logs. [Feedback guide](docs/CONTRIBUTING.md).

Reddit feedback is welcome: what feels natural, what breaks, which apps people use, and which Mac behaviors need attention. A [Reddit post draft](docs/REDDIT_POST.md) is included for sharing the project; nothing is posted automatically.

## Development, updates and license

```text
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The current suite has 295 automated tests. These validate software behavior, not every physical controller/app interaction. [Test history and limits](docs/TEST_RESULTS.txt) · [Clean-source readiness review](docs/RELEASE_AUDIT.md). GitHub Actions bootstraps and tests Windows and macOS; CI is not MacBook validation.

The [Windows repository](https://github.com/VaspariRohith/Rosense) and [Mac beta repository](https://github.com/VaspariRohith/Rosense-Mac) share the same cross-platform source. Scheduled workflows fast-forward pushed changes and test before synchronizing, without creating automation-authored commits. Schedules may be delayed; divergent histories stop synchronization for maintainer review. Local uncommitted edits and running apps are not updated automatically. See [updating](docs/USER_GUIDE.md#update-or-remove-rosense).

Original source and built-in illustrations: [MIT](LICENSE). SDL and Python dependencies have separate licenses. Optional third-party controller photos are downloaded to a local ignored cache and are not covered by the source's MIT license or bundled in this repository. See [artwork sources](docs/ARTWORK.md). RoSense is an independent project, not affiliated with Sony/PlayStation, Wispr, or Surfshark.

## Source layout

```text
rosense/
  core/          Controller state machine and keyboard codes
  controller/    SDL adapter, artwork, finish catalog and visual feedback
  dictation/     Provider preferences and activation behavior
  commands/      Voice vocabulary, capture, transport and desktop actions
  platform/
    windows/     Windows input, permissions and app activation
    macos/       Mac input and app activation (beta)
  services/      Chat cancellation and local diagnostics
  ui/            Dashboard, provider settings and button guide
  assets/        Original controller icons
docs/            Illustrated manual, testing, architecture and RCA
scripts/windows/ Native helper scripts
tests/           Automated regression and integration checks
tools/           Documentation rendering, icons and publication checks
```

`app.py` is a small compatibility launcher. You can also run `python -m rosense`;
existing launch buttons and startup tasks continue to work. Detailed setup scripts
remain at the root for easy first-time use. Settings and downloaded runtimes stay
local at the installation root and are excluded from Git.

[Architecture](docs/ARCHITECTURE.md) · [Privacy and security](docs/PRIVACY_AND_SECURITY.md) · [Contributor/CI root-cause analysis](docs/REPOSITORY_RCA.md).
