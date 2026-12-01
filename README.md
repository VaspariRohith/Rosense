# RoSense

RoSense turns a DualSense into a Windows 11 x64 mouse and a Wispr Flow dictation remote. It starts disabled and uses the controller's existing Windows pairing. Wispr Flow uses your configured microphone.

## Launch

In the configured project folder, double-click `Launch.bat`. Connect the controller over Bluetooth with USB unplugged, then click **Enable productivity mode**. Release the assigned controls and lift your fingers to arm the mappings. Click into the text field before dictating.

On a fresh checkout, run `Setup.bat` with x64 Python 3.12+ and Tcl/Tk installed. For a portable interpreter, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Setup.ps1 -Python "C:\path\to\python.exe"`. Setup verifies the SHA-256 of the pinned official SDL 3.4.20 x64 runtime, installs it when missing, saves the interpreter path locally, and runs the tests. A configured checkout launches offline.

To pair a new controller, hold Create + PS until it flashes, then select the controller under **Settings → Bluetooth & devices → Add device**.

## Controls

| Input | Action |
| --- | --- |
| R2 | Hold Ctrl + Win at 65% travel and release it at 40% by default. Double-press to forward two complete shortcut cycles to Flow. Match the shortcut in RoSense to the configured Flow push-to-talk binding. |
| Cross | Enter once per press. The focused application controls whether Enter sends the prompt. |
| Circle | Backspace on press, then repeat after 420 ms while held. |
| L3 + R3 | Release owned inputs and send Escape once. Release controls before using the mappings again. |
| Left stick up/down | Scroll vertically. Tilt farther to scroll faster. Release to stop. This direction is independent of the touchpad's natural-scrolling setting. |
| One finger | Move the pointer. Tap or physically click for left click. Hold the physical click and move one finger to drag. Double-tap within Windows click timing. |
| Two fingers | Tap or physically click for right click. Move both fingers together to scroll vertically or horizontally. |

The mouse button is selected when the physical switch goes down and held until release. The app exposes pointer and scroll sensitivity, natural scrolling, tap-to-click, and the R2 activation point. A second finger and subsequent lift reset movement baselines.

[Wispr Flow's documentation](https://docs.wisprflow.ai/articles/6391241694-use-flow-hands-free) describes double-tapping its push-to-talk binding within half a second. Check how your installed version stops a hands-free session and whether it accepts Windows synthetic input. Finish any hands-free session in Flow before exiting. RoSense skips a new R2 activation if a keyboard modifier is already down. Avoid pressing physical modifiers during an active R2 hold because Windows shares their key state. Enter and Backspace are suppressed during the simulated shortcut.

## Disable, exit, and gaming

Disable closes the controller and stops the polling loop. Exit and the title-bar close button also terminate the process. Normal cleanup releases simulated inputs owned by RoSense. Applications running at a higher privilege can reject Windows input, and force termination or a system crash can interrupt cleanup.

Bluetooth touch data uses SDL enhanced reports. SDL documents that these can affect DirectInput until the controller powers off. If a native game cannot see the controller after exit, power it off, reconnect it and try again. [SDL enhanced reporting](https://wiki.libsdl.org/SDL3/SDL_HINT_JOYSTICK_ENHANCED_REPORTS)

## Development and validation

`python -m unittest discover -s tests -v` runs the automated suite. See `TEST_RESULTS.txt` for Windows smoke results and the hardware acceptance matrix. This build is an integration prototype pending Bluetooth, installed Wispr Flow, and native game testing.

The engine is independent of hardware and output. The Windows adapter uses SendInput, the controller adapter uses SDL3 gamepad snapshots, and the Tkinter window owns the polling lifecycle. The project uses the MIT license. SDL carries its own zlib license, which setup places beside the runtime. [Official SDL runtime](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.20)
