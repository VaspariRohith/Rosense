# RoSense — your controller, your desktop

Browse from the couch. Dictate a prompt. Jump back to your editor. RoSense turns
your DualSense into a remote for everyday desktop work and vibe coding.

[Install](#install-and-start) · [Interface tour](#interface-tour) ·
[Every button](#every-controller-button) · [Voice commands](#voice-command-reference)

## Try your first flow

| Step | Controller action | What to expect |
| :--- | :--- | :--- |
| 1 | Connect and **Enable productivity mode**; release all controls. | Wait for READY. |
| 2 | **L2 double-tap**, wait for Listening, say **“Open Notepad”**, then **L2 once**. | Notepad opens; Mac uses TextEdit. |
| 3 | Focus the document with the touchpad; **hold R2** and say **“Three ideas for my next project.”** | Your dictation provider listens. |
| 4 | **Release R2**. | The words appear in the document. |
| 5 | **Hold Create**, cycle, then release. | Switch to another app. |

For vibe coding, open ChatGPT with **L1** or Claude with **R1**, focus its prompt
box, then hold R2 and describe what you want to build. Review the transcription;
**Cross / X** sends when the app uses Enter to send. RoSense handles input and
navigation; your chosen assistant does the coding.

Voice needs a separately installed, configured dictation provider. Mac is early
beta and needs broader testing. [Known issues](KNOWN_ISSUES.md).

## Install and start

### Windows 11 x64

1. Install 64-bit Python 3.12+ with Tcl/Tk. Choose the official python.org installer
   if unsure. You also need internet for setup, and a separately installed dictation
   provider for speech. RoSense does not include Wispr Flow or a speech model.
2. Download the complete repository using **Code → Download ZIP**, extract it, or
   clone it with Git. Keep all source/assets together in a writable folder.
3. Run `Setup.bat`. It selects Python, verifies/downloads SDL, installs the Python
   requirements, attempts optional artwork downloads and runs checks.
4. Start with **`Launch-Standard.bat`**. For Task Manager/elevated windows, use
   **`Launch.bat`**, which requests normal Windows administrator consent. Running
   at sign-in does not automatically bypass those permission boundaries.
5. Pair the controller in Windows Bluetooth settings: hold **Create + PS** until
   its light flashes, then select Wireless Controller. Unplug USB to test wireless.
6. Click **Enable productivity mode**. Release both sticks, triggers and buttons;
   lift your fingers from the touchpad. Wait for READY. Enable is required every run.
7. Focus a harmless document and try the pointer, clicks and R2 before using work files.

For isolated Python dependencies, use PowerShell in the project folder instead of
installing into your general Python environment:

```powershell
py -3 -m venv .venv
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1 -Python ".\.venv\Scripts\python.exe"
.\Launch-Standard.bat
```

`Setup.ps1 -Python` also accepts an explicit compatible interpreter. The selected
path is stored locally in `.python-path`. The per-process execution-policy argument
does not change system policy. Optional product artwork can fail to download;
the illustrated controller remains usable. The source package has no signed EXE.

### Mac — early beta

Follow [README-Mac.md](../README-Mac.md), including Python/Tk, Accessibility and possibly
Automation permission. In Terminal, inside the source folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
bash Setup.command
bash Launch.command
```

Mac has only rough testing and many behaviors need wider verification. Do not
assume Windows screenshots or passing CI prove that a feature works on your Mac.

## Interface tour

### Controller tab

![RoSense controller dashboard](images/dashboard.png)

*Current Windows interface with the Chroma Pearl controller skin. Mac shares the layout and has its own beta labels/shortcuts.*

| Area or button | What it means / how to use it |
| --- | --- |
| RoSense header/icon | Identifies the app. A selected cached controller skin can also change the local icon. |
| Status badge inside the DualSense card | DISABLED: no remapping. CONNECTING: waiting for connection/neutral input. READY: navigation armed. COMMAND READY: L2 can start another command while held controls remain suppressed. PAUSED: Windows permission boundary. |
| Enable/Disable productivity mode | Opens/closes controller access and starts/stops mappings. Disable before changing dictation activation settings. |
| Commands tab, beside Preferences | Voice-command instructions, examples and live status. Open command panel launches the private typed-preview/settings window when enabled and connected; opening it alone does not start the microphone or run text. |
| Controller tile, left | Live button/stick/touch feedback after connection. Face surfaces change color, sticks move and touch contacts show positions. |
| Windows · Standard / Administrator, or macOS · BETA | Input permission/platform mode. Standard Windows cannot control elevated apps; Mac needs Accessibility. |
| Controller model | Browse DualSense/Edge designs when disconnected. A connected detected model locks this selector. It does not remap buttons. |
| Finish (manual) | Select the visual finish. Remembered per model locally. Physical shell color and live LEDs are not detected. |
| Activity/status text | Shows connection, dictation, screenshot/command state or a result/error. Check it when a command seems to do nothing. |
| R2 bar and percentage | Current trigger travel, with activation threshold marker. It is not a microphone-volume meter. |
| At your fingertips tile, right | Create is first: the small button left of the touchpad switches apps/windows. Scroll this guide for individual voice/app buttons, D-pad actions, sticks and touchpad gestures. It is a reference, not a set of clickable action buttons. |
| Bottom message | Guidance, action result or diagnostic status. Logs contain state/errors, not transcribed text. |
| Exit RoSense | Stops remapping, closes controller access/helpers and exits normally. End external hands-free dictation first. |

### Preferences tab

<details>
<summary>See the guide's D-pad, stick and touchpad controls</summary>

![In-app guide scrolled to D-pad, sticks and touchpad gestures](images/controls.png)

</details>

![Dictation and pointer preferences](images/preferences.png)

The **Dictation tile** is scrollable; more provider options appear lower down.

| Setting | Meaning |
| --- | --- |
| Dictation provider | Wispr Flow preset or Custom application. Your provider must already accept the configured keyboard shortcut. |
| Press and hold to talk | R2 holds the shortcut; releasing R2 releases it. |
| Press to start / stop dictation | R2 sends one shortcut pulse per press. Use only a provider shortcut that supports toggling. |
| Keyboard shortcut | Must match the provider exactly. Default Windows Flow: Ctrl+Win; Mac: Control+Option. |
| Enable double-press for hands-free dictation | Hold-mode option. Wispr's existing native behavior is preserved. Custom providers start unchecked; enable only if compatible. |
| Double-press primary / separate shortcut | Choose the provider's compatible hands-free activation. These options are hidden when irrelevant. |
| R2 activation | Trigger squeeze needed to start, default 65%. Release threshold is 25 percentage points lower. |
| Touchpad sensitivity | Pointer travel for a finger movement. |
| Scroll sensitivity | Two-finger touchpad scrolling speed. Left-stick tilt has its own acceleration. |
| Pinch sensitivity | How much spreading/closing produces a zoom step. |
| Pinch to zoom | Enables application shortcut zoom; not native continuous trackpad magnification. |
| Tap to click | Enables light taps in addition to the physical touchpad switch. |
| Natural scrolling | Reverses touchpad scroll direction; does not reverse left-stick scrolling or pinch. |

Dictation profiles, provider shortcuts, trigger threshold, finish and command
settings persist locally. Pointer/scroll/tap/pinch controls are session settings.
Do not assume every preference is saved. Disable productivity mode to edit the
dictation method/shortcuts; re-enable afterward.

### Commands tab

![Commands tab with voice instructions, examples and live status](images/commands-tab.png)

Commands sits beside Controller and Preferences. Use L2 to give voice commands
from any app, or choose **Open command panel** for a typed preview and settings.
After completion, a fresh L2 double-tap is accepted without lifting a resting
finger first. Held navigation/buttons still wait for release to avoid stray input.

### Desktop command panel

![Desktop command panel](images/commands.png)

| Control/area | How to use it |
| --- | --- |
| Beta notices | Check platform-specific and experimental feature status in [Known issues](KNOWN_ISSUES.md). |
| Status line | Preparing, Listening, transcription, action progress or a result. A queued command shows a bounded previous-action wait; cancelled voice input shows a countdown. Wait for Listening before speaking. |
| Private text box | Receives command transcription instead of your document. Also accepts typed test commands. Return does not execute it. |
| Finish speaking | Same recording-finish request as L2 once; enabled while listening. |
| Preview typed command | Parses/displays the action without running it. It changes to Run typed command after a valid preview. |
| Run typed command | Explicitly executes a typed test through the same backend. Requires enabled productivity mode and a connected, armed controller. |
| Cancel / Escape | Discard the command and stop pending steps. Voice cancellation retains a discard buffer for up to 15 seconds; wait before more dictation. |
| Settings | Command hold-to-talk shortcut, browser selection, app/file/location aliases and Refresh apps. Command shortcut settings are separate from R2. |

## Every controller button

The mappings below are active only in productivity mode. L3/R3 mean **pressing
the stick**, not moving it. Create is the **small button left of the touchpad**;
Options is the small right button; PS is the central logo button.

| Input | Windows action | Mac beta / notes |
| --- | --- | --- |
| **R2 hold/release** | Ordinary dictation using your selected provider method. | Default Control+Option; provider compatibility needs testing. |
| **R2 double-press** | Native hands-free when enabled/supported. Later stop follows the provider's behavior. | Same intent; not all providers/Fn bindings accept synthetic input. |
| **L2 double-tap** | Enter desktop command mode. First squeeze under 250 ms; second starts within 400 ms of release. | Shared gesture; Mac native actions remain beta. |
| **L2 once while Listening** | Finish recording, wait for transcript, run a supported command. | Same workflow. A single idle tap/continuous pressure does not activate commands. |
| **Create tap / hold / release** | Previous app/window; hold cycles through Alt+Tab; release chooses. | Command+Tab cycles running apps, not all individual windows. |
| **L1** | Open/focus configured ChatGPT app, with web fallback if no native registration. | Installed app preferred; focus behavior needs testing. |
| **R1** | Open/focus configured Claude app or web fallback. | Same intent. |
| **L3 press** | Cancel active operation/recover screenshot state. While idle, best-effort stop of a supported accessible ChatGPT response; otherwise Escape. | Accessibility-based best effort. Not a universal stop for Claude/every AI app. |
| **R3 press** | Open native region capture. After crosshair appears, press for first corner, move pointer, press again to finish. | Uses macOS clipboard region capture; needs testing. |
| <img src="images/cross.png" width="24" height="24" alt="Cross"> **Cross / X** | Enter once. | Same. The focused app decides whether Enter submits a message. |
| <img src="images/circle.png" width="24" height="24" alt="Circle"> **Circle / O** | Backspace; repeats after 420 ms held. | Same. Not the global cancel button. |
| <img src="images/square.png" width="24" height="24" alt="Square"> **Square** | Ctrl+C: copy selected text/files/image when supported. | Command+C. |
| <img src="images/triangle.png" width="24" height="24" alt="Triangle"> **Triangle** | Ctrl+V: paste clipboard. | Command+V. RoSense does not automatically send/upload the pasted content. |
| <img src="images/dpad_up.png" width="24" height="24" alt="D-pad Up"> **D-pad Up** | Open/focus default browser. | Same intent. |
| <img src="images/dpad_down.png" width="24" height="24" alt="D-pad Down"> **D-pad Down** | Outlook app/web target. | Same intent. |
| <img src="images/dpad_left.png" width="24" height="24" alt="D-pad Left"> **D-pad Left** | File Explorer. | Finder. |
| <img src="images/dpad_right.png" width="24" height="24" alt="D-pad Right"> **D-pad Right — one press** | Minimize after the 600 ms recognition window. | Command+M. Two presses still minimize once. |
| **D-pad Right — three quick presses** | Close the original foreground window normally. All three within 600 ms, with release between presses. | Command+Q requests app quit, possibly affecting all its windows. Save prompts still apply. |
| **Left stick up/down** | Vertical scroll; tilt farther for faster scroll. | Same intent. |
| **Left stick left/right** | Horizontal scroll. Right tilt scrolls right; left tilt scrolls left. | Same intent; target app must support sideways scrolling. |
| **Left stick diagonal** | Scroll both axes together. Centering either axis stops only that axis. | Same. |
| **Right stick** | Move pointer, including screenshot corners. | Same intent. |
| **One finger on touchpad** | Relative pointer; light tap left-click if enabled. | Same intent. |
| **Physical touchpad click** | Left click without/together with one touch; hold and move to drag. | Same intent. |
| **Two-finger tap/click** | Right click. | Same intent. |
| **Two fingers moving together** | Vertical/horizontal scrolling. | Same intent. |
| **Two fingers apart/together** | Stepped zoom in/out. Lift both before changing gesture type. | Command+Plus/Minus; not native magnification. |
| **PS / Options / mute / Edge paddles and Fn** | No RoSense assignments. | External software may still respond; PS can open Steam if Steam configured it. |

The app switcher first advances after 650 ms, then every 350 ms while Create is
held. D-pad triple press timing and switch speed are configurable in the local
settings file. Release controls after cancellation/reconnect to rearm. Close
RoSense before playing games; it does not automatically switch gaming profiles.

## Text dictation versus commands

**R2 means text. L2 double-tap means a desktop command.**

For a note: open Notepad, focus its document, hold R2, dictate, release. For an
action: double-tap L2, wait for Listening/sound, say “Open Notepad”, then press L2
once. Keep the private command window focused until transcription finishes.
Once the app is focused and controls are released, use R2 for ordinary text.

Command mode uses the provider's **normal hold-to-talk** shortcut, not Wispr's
experimental command beta or a toggle-only shortcut. Configure it separately in
Commands → Open command panel → Settings. Stop any external hands-free session first: RoSense cannot
read the provider's microphone state. Do not assume arbitrary conversational
instructions will work; the following vocabulary is intentionally defined.

## Voice-command reference

These are implemented phrases. App registration, focus rules, language, version,
first-run dialogs and permissions can still prevent an action. Try a typed preview
first to separate command parsing from speech/provider issues.

| Say | Intended action / requirements |
| --- | --- |
| Open Notepad / Launch Notepad / Start Notepad | Open/focus the installed app. No extra blank document requested just by activation. Mac maps Notepad to TextEdit. |
| Open Edge / Open Chrome / Open Firefox | Open/focus the named installed app. Missing apps produce a lookup error; no silent web fallback for general voice app launching. |
| Open browser | Reuse the original supported browser or activate default/configured browser. |
| Open a new tab in Notepad / New Notepad tab | Add a blank tab using Ctrl+N. Modern tabbed Notepad required. |
| Open a new window in Notepad / Open Notepad in a new window | Separate Notepad window, Ctrl+Shift+N. |
| Open a new tab / Open a new window | Target original Notepad/TextEdit if applicable; otherwise original/default browser. |
| Open a new tab in the same browser | Explicitly target browser even if the original app was Notepad. |
| Open Edge and go to history | Full Edge History page in a tab. Chrome/Brave supported; Firefox/Safari use their native History actions. |
| Open history / Show my history | History in the original/default browser. |
| Duplicate this tab | Duplicate current tab in Windows Edge only; different from opening a blank tab. Other browsers report unsupported. |
| Search for electric cars / Search the web for electric cars / Look up electric cars | New Google results tab; search text is data, not executable code. |
| Open Word / Open Excel | Activate the installed desktop app. |
| New Word document / Open a Word document | Activate Word, request blank document. Office dialogs may need attention. |
| New Excel workbook / Open an Excel sheet | Activate Excel, request blank workbook. |
| Open file budget | Open the file saved under spoken alias budget in Command settings. Not a scan of private folders. |
| Open a new tab in TextEdit / Open a new window in TextEdit | Mac beta equivalents. Tab requires exposed English File → New Tab menu; window uses Option+Command+N. |

### Aliases and new applications

Commands → Open command panel → Settings lets you:

- Set the command hold shortcut and default browser (e.g. Microsoft Edge).
- Add an application alias for a local exe, launcher-created lnk or Mac app bundle.
- Add a file alias for docx/xlsx/doc/xls/txt/pdf/csv/pptx, then say “Open file NAME”.
- Refresh apps. Discovery also refreshes after an unknown-name lookup.

Use the app's displayed Start-menu name on Windows. Portable apps/games may need
a shortcut alias. RoSense can request a game launch; it does not infer commands
inside arbitrary games. Similar/ambiguous names produce an error rather than a
fuzzy guess. “Open” does not mean execute arbitrary terminal/Python code.

## Screenshot and paste example

1. Press R3 once to open native capture. Wait for the crosshair; presses during
   the opening delay are ignored.
2. Move pointer to first corner, press R3, move to opposite corner, press R3.
3. Native capture places the image on the clipboard; OS auto-save settings remain
   under your control. L3 cancels; an abandoned selection times out after 30 seconds.
4. Switch to the destination, focus its input and press Triangle to paste. RoSense
   does not automatically submit/upload. Square is not needed after a native snip.

## Cancel, disconnect and close

L3 cancels active RoSense state and releases owned inputs. Voice cancellation
invalidates the command session and retains a discard-only buffer for up to
15 seconds to avoid executing delayed text. **Stay in it until it clears before
more dictation or changing documents.** External providers may still finish
processing; RoSense cannot retract text already committed by another app.

Disable, disconnect and normal exit release owned controller inputs and close
helper/controller access. Reconnect needs neutral controls. End external hands-free
before exit. A forced kill, crash or permission mismatch can bypass normal cleanup.
An already launched app or accepted VPN request cannot be undone by cancellation.

## Troubleshooting

| Symptom | Try |
| --- | --- |
| No controller action | Enable productivity mode; release all controls; check connection/status. Only DualSense-family controllers are targeted. |
| Task Manager blocks control | Use administrator Launch.bat. Standard mode pauses over protected windows. Handle UAC yourself. |
| Unexpected Steam/duplicate actions | Check Steam desktop mappings/other remappers manually. RoSense does not change them. |
| Dictation doesn't start | Verify provider is installed/running, microphone chosen there and shortcut matches. Try its physical shortcut first. |
| L2 does nothing | Two distinct quick squeezes/releases, not one hold. Stop external hands-free; wait for Listening. |
| Voice fails but typed preview works | Provider shortcut, transcription delivery or focus issue. Keep the private box focused. |
| App opens but action fails | Check status/result, app dialogs and exact phrase. Test via typed command. Focus is verified before follow-up keys. |
| An experimental integration does not complete an action | Check [Known issues](KNOWN_ISSUES.md) and use the target app directly. |
| Mac feature fails | Early beta: check Accessibility/Automation, English menus where required, exact version and reproduction steps. |
| Wrong/missing skin | Finish is manual. Missing optional image uses illustration. Cached skins work offline; shell/LED color is not detected. |
| No pinch zoom | Enable pinch; spread apart, lift both fingers between gestures; target app must support shortcut zoom. |
| Controller not recognized in a game after exit | Power it off/reconnect; SDL enhanced reports can persist until power-cycle. Native game/Bluetooth support varies. |
| Invalid local configuration | Close RoSense, back up/rename the relevant local settings file, restart/reconfigure. Don't upload personal configuration wholesale. |

## Update or remove RoSense

**Privacy-history cleanup:** if your clone predates the cleanup, download/clone
a fresh copy into a new folder, preserve ignored preferences privately, then run
setup. Do not merge an old clone into the cleaned history. The normal update
steps below apply to new/cleaned clones. See [privacy details](PRIVACY_AND_SECURITY.md).


For a clean Git clone, commit/stash deliberate edits, `git pull --ff-only`, rerun
setup if dependencies changed, and restart. Mac also has `bash Update.command`.
ZIP users should extract a fresh complete version; preserve only deliberate local
preferences after backing them up. The two GitHub repositories periodically sync
pushed source; this does not update running apps or local uncommitted files.

Close RoSense before removing its folder. If you explicitly enabled Windows
startup with StartWithWindows.bat, run StopStartingWithWindows.bat first. No
startup task is installed automatically. External provider accounts/apps and
Windows controller pairing are separate and are not removed by RoSense.

## Privacy, limitations and feedback

RoSense does not record audio or load an LLM. Your provider handles audio,
transcription, its account and its own network/privacy policy. Setup fetches
dependencies/SDL and optional artwork. User-requested web/app actions can open
networked services. The command helper uses authenticated local-loopback IPC.
RoSense's logs avoid transcripts, clipboard content and screenshots; preferences
can contain selected local paths, so review anything before sharing it.

Please report successes and bugs through [CONTRIBUTING.md](CONTRIBUTING.md).
Mac beta, controller variants and different app versions particularly need testers.
Help make controller-first desktop use feel more natural. Share what worked,
what interrupted your flow and what you would like to do next. [Manual acceptance tests](COMMAND_TESTING.md) and
[test history](TEST_RESULTS.txt) distinguish automated checks from hardware reports.

## Command recovery and app focus

If you cancel during an app action, a new L2 command can start after the old
worker stops. The panel retains one replacement request and shows a wait of up
to five seconds; if the worker is still stopping, it returns a clear retry result.
Cancelled voice recording/transcription still needs a 15-second late-text guard,
with a countdown. Wait for Ready before dictating again.

“Open Notepad” should select the existing window, restoring it if minimized.
RoSense verifies foreground focus before follow-up keys. If the OS blocks focus
or you switch to another app during the handoff, it stops and reports that result.
[Root-cause analysis and retest steps](COMMAND_RECOVERY_RCA.md).
