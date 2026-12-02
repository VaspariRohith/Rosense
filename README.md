<p align="center"><img src="docs/images/hero.svg" alt="RoSense — Your desktop. On a controller. Lean back, browse, speak, switch and keep building." width="1280"></p>

<p align="center"><a href="#get-started">Get started</a> · <a href="#your-controller-cheat-sheet">Controller map</a> · <a href="#try-it-vibe-code-from-your-controller">Try vibe coding</a> · <a href="#speak-a-command-make-something-happen">Voice commands</a> · <a href="README-Mac.md">Mac beta</a></p>

<p align="center"><a href="https://github.com/VaspariRohith/Rosense/actions/workflows/test.yml"><img src="https://github.com/VaspariRohith/Rosense/actions/workflows/test.yml/badge.svg" alt="Windows and macOS checks"></a> · Windows preview · Mac beta · MIT</p>

# Vibe coding, now with a gamepad.

**Turn your PS5 controller into an advanced voice-controlled productivity tool for vibe coding.** Kick back, move the cursor, scroll through ideas, dictate your next prompt and jump between apps—without reaching for a keyboard and mouse for every little action.

RoSense brings the fun of a controller to the things you do between gaming sessions. Browse from the couch. Talk through an idea. Capture a UI bug and paste it into your AI chat. Keep the flow going.

| 🎙️ Speak your next move | 🕹️ Navigate from your seat | ⚡ Keep creating |
| :--- | :--- | :--- |
| Dictate text with **R2**. Give desktop commands with **L2 ×2**. | Touchpad pointer, stick scrolling, clicks, dragging and pinch zoom. | Switch apps, copy/paste, open your AI apps and capture screenshots. |

## This is RoSense

<p align="center"><img src="docs/images/dashboard.png" alt="Current RoSense interface with the Chroma Pearl DualSense skin and colored button guide" width="960"></p>

<p align="center"><sub>Current Windows interface · Chroma Pearl finish · Mac shares the layout and is in beta.</sub></p>

Choose a controller finish and see button presses, stick motion and touch contacts on the controller itself. DualSense and DualSense Edge have their own visual catalogs. Finish selection is manual; physical shell color is not detected.

## Why I built RoSense

It started with a simple idea: **a small remote with a voice button and an Enter button.** I wanted to speak a prompt, send it, and keep going without reaching for the keyboard every time.

Then I thought, *what if I added a trackpad too?* That was when I realized my PlayStation controller already had a touchpad, sticks, triggers and plenty of buttons.

**My PlayStation controller already had the pieces I was looking for.**

So I turned it into RoSense. A voice button and Enter grew into a desktop remote for navigating, dictating, switching apps and giving commands. Now vibe coding feels a little more like playing a game.

## Your controller cheat sheet

**Enable productivity mode first.** These mappings work while it is enabled. L3/R3 mean clicking the stick. **Create** is the small button to the left of the touchpad.

### Voice, apps and flow

| Button | What you do | What happens |
| :--- | :--- | :--- |
| **R2** | Hold → speak → release | Dictate into the focused text field with Wispr Flow or your configured provider. |
| **R2 ×2** | Double-press, when hands-free is enabled | Start compatible hands-free dictation. Optional; custom providers start with this off. |
| **L2 ×2** | Double-tap → wait for Listening → speak | Start a **desktop command**, such as “Open Notepad.” |
| **L2** during a command | Press once | Finish speaking and run the recognized command. |
| **Create** | Tap, or hold and release | Switch apps/windows. Hold to cycle; release to choose. Mac cycles running apps. |
| **L1** | Press | Open or focus **ChatGPT**. Installed app preferred; web fallback if unavailable. |
| **R1** | Press | Open or focus **Claude**. Installed app preferred; web fallback if unavailable. |
| **L3** | Press | Cancel command/capture. While idle, request ChatGPT Stop where its accessible control is available. |
| **R3** | Press; wait for crosshair, then R3 for each corner | Open region capture, mark the first corner, then the opposite corner. Paste with Triangle. |

### The familiar four

| Button | Action | Use it for |
| :--- | :--- | :--- |
| <img src="docs/images/cross.png" width="28" height="28" alt="Blue Cross"> **Cross / X** | **Enter** | Confirm, or send a prompt when the app uses Enter to send. |
| <img src="docs/images/circle.png" width="28" height="28" alt="Red Circle"> **Circle / O** | **Backspace** | Fix the last character; hold to repeat. |
| <img src="docs/images/square.png" width="28" height="28" alt="Pink Square"> **Square** | **Copy** | Copy selected text, a file or a supported image. |
| <img src="docs/images/triangle.png" width="28" height="28" alt="Green Triangle"> **Triangle** | **Paste** | Paste clipboard text or a screenshot into the focused app. |

### D-pad shortcuts

| Button | Action |
| :--- | :--- |
| <img src="docs/images/dpad_up.png" width="26" height="26" alt="D-pad Up"> **D-pad Up** | Open or focus your **browser**. |
| <img src="docs/images/dpad_down.png" width="26" height="26" alt="D-pad Down"> **D-pad Down** | Open or focus **Outlook**. |
| <img src="docs/images/dpad_left.png" width="26" height="26" alt="D-pad Left"> **D-pad Left** | Open or focus **File Explorer** on Windows / **Finder** on Mac. |
| <img src="docs/images/dpad_right.png" width="26" height="26" alt="D-pad Right"> **D-pad Right — 1 press** | **Minimize** the current window. |
| <img src="docs/images/dpad_right.png" width="26" height="26" alt="D-pad Right"> **D-pad Right — 3 quick presses** | **Close** the window on Windows / **quit** the app on Mac. Save prompts still apply. |

### Pointer and gestures

| Control | Action |
| :--- | :--- |
| **Touchpad · one finger** | Move the pointer. Tap to click when enabled. |
| **Touchpad · physical click** | Left-click; hold and move to drag. |
| **Touchpad · two-finger tap/click** | Right-click. |
| **Touchpad · two fingers moving together** | Scroll vertically or horizontally. |
| **Touchpad · pinch / spread** | Zoom out / in using app zoom shortcuts. |
| **Left stick · up/down/left/right** | Scroll vertically or sideways. Tilt diagonally for both axes; farther for faster scrolling. |
| **Right stick** | Move the pointer, including screenshot corners. |

PS, Options, mute and Edge paddles/Fn have no RoSense action. PS may still invoke Steam through Steam's own settings. [Full mappings and timing](docs/USER_GUIDE.md#every-controller-button).

## Try it: vibe code from your controller

**Your voice writes the prompt. Your controller handles the flow.**

1. **Press L1** for ChatGPT, or **R1** for Claude. Use the touchpad to focus the prompt box. You can also open your preferred coding assistant yourself.
2. **Hold R2** and say:

   > Build a dark-mode dashboard with three cards, a search bar and a clean mobile layout.

3. **Release R2.** Your provider transcribes the words into the prompt box. Review them, then press **Cross / X** to send if that app uses Enter to send.
4. **Scroll with the left stick.** Hold **Create** to cycle to your editor or preview, then release to select it.
5. Want to show the assistant a UI problem? **R3** opens region capture. Mark both corners with R3, return to the chat and press **Triangle** to paste. Hold R2 to explain what you want changed.

RoSense handles navigation and dictation; your chosen AI assistant handles the coding. Voice needs a separately installed dictation provider. The default R2 behavior is **hold to talk**; toggle and compatible hands-free modes are available in Preferences.

## Speak a command. Make something happen.

**R2 writes text. L2 ×2 asks your desktop to do something.**

Double-tap **L2** → wait for **Listening** → say one command → press **L2 once** to finish. After completion, a fresh L2 double-tap starts the next command, even if a finger is resting on the touchpad. Keep the command panel focused until transcription completes. **L3 cancels.**

| Say this | Try this result |
| :--- | :--- |
| **“Open Notepad”** | Start a note. Mac opens TextEdit instead. |
| **“Open Edge”** / **“Open Chrome”** | Open or focus an installed browser. |
| **“Search for mechanical keyboard layouts”** | Open a browser search. |
| **“Open Edge and go to history”** | Go straight to browser history. |
| **“Open a new tab in the same browser”** | Add a blank browser tab. |
| **“Open a new tab in Notepad”** | Add a blank tab in modern tabbed Notepad. |
| **“Open Notepad in a new window”** | Create a separate Notepad window. |
| **“New Word document”** | Open Word and request a blank document. |
| **“New Excel workbook”** | Open Excel and request a blank workbook. |
| **“Open file budget”** | Open the file you assigned to the alias **budget**. |

**Try a complete flow:** say **“Open Notepad”** with L2, then hold **R2** and dictate **“Three ideas for my next project…”** Release R2 and watch the text appear. You have just launched an app and written a note from your controller.

Installed apps can be launched by name. **Commands → Open command panel → Settings** lets you add aliases for portable apps or files. These are defined commands, not an autonomous desktop agent; app dialogs and versions can affect results. [More examples](docs/USER_GUIDE.md#voice-command-reference).

## Get started

You need a **DualSense or DualSense Edge**, **64-bit Python 3.12+ with Tk**, and Windows 11 x64 or macOS. Connect by **USB or Bluetooth**. For voice, install Wispr Flow or another compatible shortcut-based provider separately.

| Windows | Mac · beta |
| :--- | :--- |
| [Download Windows source](https://github.com/VaspariRohith/Rosense/archive/refs/heads/main.zip) | [Download Mac source](https://github.com/VaspariRohith/Rosense-Mac/archive/refs/heads/main.zip) |
| Extract → run **Setup.bat** → **Launch-Standard.bat**. | Follow the [Mac setup guide](README-Mac.md), including Accessibility permission. |
| For Task Manager/elevated apps, **Launch.bat** requests administrator consent. | **Early beta:** roughly tested, bugs expected, more MacBook testing needed. |

1. Connect your controller. For Bluetooth pairing, hold **Create + PS** until the lights flash, then select Wireless Controller.
2. Click **Enable productivity mode**. Release all controls and lift your fingers until **READY** appears.
3. In **Preferences**, match the dictation shortcut to your provider. Wispr defaults: **Ctrl+Win** on Windows, **Control+Option** on Mac.
4. In **Commands → Open command panel → Settings**, match the command shortcut to the provider's **normal hold-to-talk** shortcut too. This is separate from the R2 profile.
5. Try the Notepad flow above. Stop external hands-free dictation before entering command mode or closing RoSense.

No signed installer/app bundle yet; this is a source-based preview. Setup installs dependencies and downloads the verified SDL runtime and optional artwork. [Detailed setup](docs/USER_GUIDE.md#install-and-start).

## A few things to know

**Windows is a community preview. Mac is an early beta.** App/OS differences still need testing. Close RoSense before gaming; normal exit disables remapping. Pinch uses stepped app zoom, and Mac app switching cycles apps rather than individual windows. [Known issues and experimental integrations](docs/KNOWN_ISSUES.md).

Found something awkward—or a setup that works beautifully? [Open an issue](https://github.com/VaspariRohith/Rosense/issues) with your OS, controller and steps. Keep private dictation, account details and local settings out of reports.

<details>
<summary><strong>For builders: source, checks, privacy and updating</strong></summary>

The `rosense/` package groups controller, core, commands, dictation, UI, platform and service modules. [Architecture](docs/ARCHITECTURE.md) · [Contributing](docs/CONTRIBUTING.md).

```text
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python tools/check_publication.py --history
```

The suite contains 331 automated tests; physical-controller and app testing remain separate. Both repositories share source and synchronize by fast-forwarding existing commits. Local edits and running apps do not update automatically.

**Older checkout?** History was cleaned for privacy. Use a fresh clone rather than merging old history; preserve local preferences privately. [Privacy and updates](docs/PRIVACY_AND_SECURITY.md).

</details>

---

[User manual](docs/USER_GUIDE.md) · [Dictation setup](docs/DICTATION.md) · [Known issues](docs/KNOWN_ISSUES.md) · [MIT license](LICENSE)

Independent project. PlayStation/DualSense and other product names belong to their owners. Screenshot artwork and dependencies have separate attribution in [artwork notes](docs/ARTWORK.md).
