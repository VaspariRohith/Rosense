# RoSense

RoSense turns a DualSense or DualSense Edge into a Windows 11 x64 mouse and a dictation remote. It includes a Wispr Flow preset and custom keyboard-shortcut providers. It starts disabled and uses the controller's existing Windows pairing. Your dictation provider uses its configured microphone.

## Launch

In the configured project folder, double-click `Launch.bat`. Connect the controller over Bluetooth with USB unplugged, then click **Enable productivity mode**. Release the assigned controls and lift your fingers to arm the mappings. Click into the text field before dictating.

On a fresh checkout, run `Setup.bat` with x64 Python 3.12+ and Tcl/Tk installed. For a portable interpreter, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Setup.ps1 -Python "C:\path\to\python.exe"`. Setup verifies the SHA-256 of the pinned official SDL 3.4.20 x64 runtime, installs it when missing, saves the interpreter path locally, and runs the tests. A configured checkout launches offline.

To pair a new controller, hold Create + PS until it flashes, then select the controller under **Settings → Bluetooth & devices → Add device**.

## Dashboard & controller appearance

The window now has a dark dashboard, a graphical DualSense with live button,
stick and touch indicators, an R2 meter, and separate Controller and Preferences
tabs. Preferences keeps the existing shortcut, trigger, touchpad and scroll
controls. Enable productivity mode to use the mappings. Closing the window or
choosing Exit still terminates remapping completely.

Face buttons now fill with their own colors and shift/shade when pressed.
Both stick caps move with their axes, including horizontal left-stick movement
for visual feedback only. L3/R3 compress and tint the cap, and L1/R1 have visible
depressed shoulder surfaces. D-pad presses fill their corresponding arms.
Touchpad contacts retain the dot markers. Quick button taps remain visible for
at least 90 ms without delaying or changing the actual input action. Disable or
disconnect clears visual holds immediately. The renderer reuses unchanged frames
and the dashboard still paints at up to 30 frames per second.

Choose **Controller model** to browse DualSense or DualSense Edge templates.
Connecting a controller automatically selects its detected model and locks
that selector until disconnect or disable. **Finish (manual)** offers 45
verified templates across both models, including the standard colors, Chroma,
Deep Earth, Hyperpop, Prism, and numerous limited editions. Edge has Classic
White, Midnight Black, and 30th Anniversary reference artwork.

Each model remembers its own finish and updates the controller picture and
window icon. Select another finish when swapping differently colored controllers
of the same model. Model identification uses Sony hardware IDs, with a device-name
fallback when IDs are unavailable. It does not identify shell color.
Physical shell finish and current LED RGB are not reported through RoSense's
SDL backend. The blue lighting in a product photo is part of that photo.

Archived images that show an angled view, scene or exploded controller are
labelled as archival references. They show a separate animated control diagram
below the image. The catalog is a
verified snapshot, not a claim to cover every regional or promotional release.
Concord and Hogwarts Legacy artwork could not be verified through the available
sources and is not included. See [ARTWORK.md](ARTWORK.md) for the complete list.

Setup installs Pillow 13.0.0 and downloads optional official Sony product images
into a local cache. This configured Windows checkout already has them. Normal
launching and finish selection work offline. If images are unavailable, an
original vector illustration and controller icon remain available. See
[ARTWORK.md](ARTWORK.md) for sources and attribution. Sony photos and generated
photo icons are excluded from Git and source archives.

Close any running copy and reopen `Launch.bat` to load this update. Verify the
window and icon at your display scale, and try each finish. The appearance
update has automated and hidden-window checks, with desktop visual inspection
and physical-controller testing left to the user.

## Controls

The dashboard guide uses equal-size colored PlayStation face-button artwork
with separate Enter, Backspace, Copy and Paste labels. Each D-pad direction has
its own highlighted icon and full button name; D-pad right explicitly shows
one press to minimize and three quick presses to close.

The **Preferences → Dictation** card offers **Press and hold to talk** and
**Press to start / stop dictation**. Only hold-to-talk exposes the optional
**Enable double-press for hands-free dictation** checkbox. Custom providers
start with it unchecked. When enabled, choose native double-press of the primary
shortcut or a separate hands-free shortcut. Wispr Flow keeps its working hold
and native double-press defaults. Profiles and shortcuts save automatically and
are kept independently per provider. See [DICTATION.md](DICTATION.md) for timing,
compatible provider behavior and cleanup details.

| Input | Action |
| --- | --- |
| R2 | Uses the selected dictation method and configured shortcut. The Wispr Flow preset holds Ctrl+Win at 65% travel and releases at 40%, with native double-press hands-free preserved. Custom hands-free is opt-in. |
| Cross | Enter once per press. The focused application controls whether Enter sends the prompt. |
| Circle | Backspace on press, then repeat after 420 ms while held. |
| L3 press | Stop the active ChatGPT response using its visible Stop button. Escape cancels other active operations. Release controls before rearming. |
| L1 / R1 | Open or focus ChatGPT / Claude. |
| L2 | Hold to open the app switcher and cycle through open windows. Release to select. Tap for the previous window. |
| Right stick | Move the pointer, including during screenshot selection. |
| R3 | Start native screenshot capture on one press (Win+Shift+S). After the crosshair appears, press R3 to start the region, move to the opposite corner, then press R3 to finish. Physical touchpad press-and-drag also works. |
| Square / Triangle | Ctrl+C / Ctrl+V. |
| D-pad up / down / left | Default browser / Outlook / File Explorer. |
| D-pad right | Minimize the foreground window after 600 ms. Three presses within 600 ms close that window normally. |
| Left stick up/down | Scroll vertically. Tilt farther to scroll faster. Release to stop. This direction is independent of the touchpad's natural-scrolling setting. |
| One finger | Move the pointer. Tap or physically click for left click. Hold the physical click and move one finger to drag. Double-tap within Windows click timing. |
| Two fingers | Tap or physically click for right click. Move both fingers together to scroll vertically or horizontally. |
| Pinch | Spread two fingers apart to zoom in. Bring them together to zoom out. Lift both fingers before switching between pinch and scrolling. |

Screenshot recovery: L3 cancels capture. App/edit buttons and L2/R2 abandon a
pending capture before running their command. Capture times out after 30 seconds
(refreshed when a drag starts), so it cannot keep the mappings suspended
indefinitely. Windows also observes clipboard sequence changes and physical
Escape without reading clipboard contents. Choose rectangular mode in the
native overlay if Windows retained another mode. See [input RCA and full mapping
audit](INPUT_RCA.md). Diagnostic state/errors save locally in
`.runtime/rosense.log`; restart `Launch.bat` to load this fix.

The mouse button is selected when the physical switch goes down and held until release. The app exposes pointer, scroll and pinch sensitivity, natural scrolling, tap-to-click, a pinch-to-zoom toggle, and the R2 activation point. A second finger and subsequent lift reset movement baselines.

Pinch recognition is enabled by default. RoSense distinguishes changing finger
separation from moving both fingers together, then keeps that gesture type until
the contact pair changes. This avoids mixing zoom and page scrolling. Pinch
sensitivity is adjustable from 50% to 200% in Preferences. Natural-scroll direction
does not reverse zoom. Tiny movement is filtered, and large report jumps are bounded.

Zoom uses ordinary application shortcuts rather than a Precision Touchpad driver.
Windows sends brief Ctrl+wheel steps. Mac sends Command+Plus/Minus. It changes page
zoom in steps in apps supporting those actions, rather than reproducing native
continuous touchpad magnification. See [Microsoft Edge zoom support](https://support.microsoft.com/en-us/accessibility/edge/accessibility-features-in-microsoft-edge)
and [Safari zoom shortcuts](https://support.apple.com/en-au/guide/safari/cpsh003/27.0/mac/27).
Zoom is suppressed during dictation, screenshot selection, mouse dragging, the app
switcher and preheld keyboard modifiers. Each zoom pulse releases its owned keys
immediately, including on an injection failure. Physical Bluetooth pinch behavior
and actual Mac zoom remain pending user testing.

[Wispr Flow's documentation](https://docs.wisprflow.ai/articles/6391241694-use-flow-hands-free) describes double-tapping its push-to-talk binding within half a second. Check how your installed version stops a hands-free session and whether it accepts Windows synthetic input. Finish any hands-free session in Flow before exiting. RoSense skips a new R2 activation if a keyboard modifier is already down. Avoid pressing physical modifiers during an active R2 hold because Windows shares their key state. Enter and Backspace are suppressed during the simulated shortcut.

## Task Manager, native ChatGPT and startup

Close any running copy and reopen `Launch.bat`. Approve the Windows
administrator prompt to control Task Manager and other elevated windows. The
dashboard shows **Windows · Administrator**. `Launch-Standard.bat` keeps normal
permissions, pauses over protected windows and resumes when focus returns.

L1 now discovers the installed ChatGPT app even with an existing settings file,
including registrations whose package name contains Codex. It focuses the native
app instead of a browser tab, or launches the installed app when closed.
Explicit custom targets remain available.

Optional: run `StartWithWindows.bat` once to register administrator startup at
sign-in. The visible app starts with productivity mode disabled and stays closed
when you exit. `StopStartingWithWindows.bat` removes startup. Installation still
needs Windows approval. See [Windows access and launch details](WINDOWS_ACCESS.md).

## Disable, exit, and gaming

Disable closes the controller and stops the polling loop. Exit and the title-bar close button also terminate the process. Normal cleanup releases simulated inputs owned by RoSense. Applications running at a higher privilege can reject Windows input, and force termination or a system crash can interrupt cleanup.

Bluetooth touch data uses SDL enhanced reports. SDL documents that these can affect DirectInput until the controller powers off. If a native game cannot see the controller after exit, power it off, reconnect it and try again. [SDL enhanced reporting](https://wiki.libsdl.org/SDL3/SDL_HINT_JOYSTICK_ENHANCED_REPORTS)

## Development and validation

`python -m unittest discover -s tests -v` runs the automated suite. See `TEST_RESULTS.txt` for Windows smoke results and the hardware acceptance matrix. This build is an integration prototype pending Bluetooth, installed Wispr Flow, and native game testing.

The engine is independent of hardware and output. The Windows adapter uses SendInput, the controller adapter uses SDL3 gamepad snapshots, and the Tkinter window owns the polling lifecycle. The project uses the MIT license. SDL carries its own zlib license, which setup places beside the runtime. [Official SDL runtime](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.20)

## Updated mapping configuration

Local launch targets and gesture timing are in local_settings.json beside app.py.
Edit this file with RoSense closed and restart to apply changes. Targets accept
an executable path, URL, protocol or shell:AppsFolder application ID. Window
titles are case-insensitive substring matches. Explorer uses its window class.
Windows may block foreground activation. RoSense then shows a status message
and L2 can switch to the target. The browser button identifies existing windows
by executable and normalized title before launching. A three-second launch cooldown limits repeats.

On this PC, the discovered ChatGPT registration points to Codex, so ChatGPT
defaults to https://chatgpt.com. Claude and Outlook use discovered Windows app
IDs. The browser uses the registered HTTPS handler, currently Microsoft Edge.
These application targets can be edited independently. D-pad Right controls
the foreground window.

L3 cancels on a single press. Right-stick dead zone defaults to
15%, maximum speed to 1400 pixels/second, and acceleration exponent to 1.6.
The screenshot opening delay defaults to 800 ms. Pointer and scroll polling
remain nonblocking. Existing touchpad and left-stick sensitivities are retained.

Windows requests rectangle capture through the native Snipping Tool URI.
The R3 opening action is immediate. Overlay readiness and completion still
need physical controller verification on this installation.
The opening delay is a fallback, and R3 presses during that delay are ignored.
If the overlay closes manually, press L3 to reset RoSense before
starting another operation. L3 also sends Escape before releasing a selection.
During the overlay, competing app, editing and copy/paste shortcuts are suppressed.

R2 still forwards the configured Wispr Flow shortcut. RoSense has no audio or
transcription pipeline of its own. L3 press releases that shortcut and
sends Escape to Flow. Flow controls cancellation of in-flight transcription, so
discarding late text cannot be guaranteed by RoSense. Test that behavior in Flow.
After cancellation, release controls before rearming. Cleanup releases owned
inputs on disable, disconnect and close. In screenshot states it sends Escape
before mouse-up to reduce the risk of completing a capture during cleanup.

From PowerShell in D:\Projects\Rosense, run the configured build with
& .\.runtime\python\python.exe app.py
or double-click Launch.bat. Run the automated suite with
& .\.runtime\python\python.exe -m unittest discover -s tests -v

The latest update passes 51 automated tests and a Windows UI/configuration
smoke test. Two native browser activations focused the existing Edge window.
Screenshot clipboard capture, multi-monitor/DPI behavior, and Flow cancellation
still need physical verification. User testing confirmed Outlook, Explorer and
image paste with the earlier mapping update.

## Windows and Mac source synchronization

See README-Mac.md for Mac setup and the native shortcut equivalents. Both
platforms share engine.py and the SDL reader. Platform-specific input and app
activation adapters select the native OS behavior.

The public repositories are VaspariRohith/Rosense and
VaspariRohith/Rosense-Mac. The sync-repositories GitHub Actions workflow merges
each counterpart's pushed main branch about every 30 minutes, tests it and
pushes only if successful. Merge conflicts stop the job for review. Local
uncommitted changes and installed/running applications require normal Git
update and restart steps. Check each repository's Actions page for test and
synchronization results.

The Windows and Mac version now pass 51 automated tests on Windows, including
mocked Mac output checks. GitHub CI passed on Windows and macOS.
MacBook hardware integration remains NOT TESTED.

## D-pad Right window controls

Press once to minimize. The action waits 600 ms from the first press so three
quick presses can close the original window. Two presses minimize once.
Each press requires a release. Configure the total recognition window with
window_triple_press_ms in local_settings.json (default 600, range 300-1200).
If focus changes, the pending action is canceled. Dictation, screenshot mode,
disable, disconnect and L3 cancellation also discard pending window actions.
Close uses the application's normal window-close handling, including save
prompts. Test the gesture in a disposable window before using it with work.

## Cycling through open apps with L2

Hold L2 past the activation threshold. The native switcher opens and initially
highlights the previous app/window. After 650 ms it advances, then continues
every 350 ms while L2 stays held. Release below the release threshold to select
the highlighted entry. This keeps Alt held on Windows and Command held on Mac.
The native OS determines which windows/apps appear in its switcher.

Adjust switch_initial_delay_ms and switch_repeat_interval_ms in local settings
to tune the speed. Other mapped shortcuts are suppressed while the switcher
is active. L3 press cancels. Disable, disconnect and close send Escape
before releasing the switcher modifier. Release controls before rearming.

## Single-press L3 cancellation

One L3 press immediately cancels the app switcher, screenshot selection, or
active dictation shortcut. In ordinary navigation it also searches the
foreground ChatGPT webpage for its visible, enabled Stop button and invokes
it through native accessibility. This supports browsers where Escape does
not stop the response. The webpage must be focused.

The helper verifies a chatgpt.com or chat.openai.com document and the same
foreground window before acting. Its status appears below the input state.
It reads accessibility button names and document URLs. It does not read or log
conversation text. The helper is limited to three seconds and is terminated
on Disable or Exit. On macOS it uses the existing Accessibility permission.
The former double-press timing setting is no longer used.

Native Windows inspection verified the current ChatGPT page is accessible.
Stopping an actual streaming response and the Mac accessibility counterpart
still require physical testing. Custom or localized Stop labels may need an
updated label list.
