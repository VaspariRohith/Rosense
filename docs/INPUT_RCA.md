# Touchpad click and screenshot lockout RCA

Historical mapping note: the later local command-mode build moves app switching
from L2 to Create and adds L2 double-tap command capture. The RCA below records
the earlier failure and audit. Current behavior: [COMMAND_MODE.md](COMMAND_MODE.md).

Date: 2026-12-01. Baseline: fa20acd. This report separates reproduced code
defects from the physical-controller sequence, which has not been observed.

## Findings

1. **Confirmed state-machine defect.** Starting R3 capture set SNIP_OPENING,
   then assumed SNIP_READY after 800 ms. There was no completion observation or
   timeout. In those states touchpad physical clicks were deliberately ignored,
   while editing and application shortcuts were suppressed. A missing overlay,
   external cancellation, or selection completed with another mouse could leave
   the mapper waiting indefinitely. The engine remained enabled, but appeared
   unresponsive. Four touchpad clicks followed by Enter/Copy reproduces this in
   an automated input trace: no clicks or shortcuts were emitted before the fix.
   There is no four-click disable gesture in the code.
2. **Confirmed launch integration mismatch; observed Windows result is user
   reported.** Windows used os.startfile with the new ms-screenclip capture URI,
   without a callback or result contract. Microsoft's current protocol specifies
   packaged Launcher.LaunchUriAsync plus a registered callback for the callback
   flow, or LaunchUriForResultsAsync for the result flow. Shell execution did
   not provide that contract. Shell launch returning did not prove capture
   actually started. This explains a plausible route to the reported Snipping
   Tool home window, but we did not replay the launch on the user's desktop.
3. **Confirmed release-path defect.** R3 selection handling was inside the
   modifiers-clear gate, including finishing an existing drag. A physical
   keyboard modifier could prevent R3 from sending its owned mouse-up. Mouse
   ownership also did not distinguish touchpad-held clicks from R3-held drags.
4. **Button-ID mix-up ruled out in the current code.** All 13 mapped normalized
   button IDs match SDL 3.4.20's header and the installed DLL's string API.
   TOUCHPAD is normalized 20. SDL maps the PS5's raw HID b11 to TOUCHPAD; it is
   not normalized 11, which is D-pad up. The mapping was not changed to a guessed
   raw number. Actual Bluetooth reports and interference from other software
   remain outside this automated audit.

## Changes

- Windows R3 now sends the supported Win+Shift+S capture-overlay shortcut through
  the engine's tracked keyboard ownership. All shortcut keys release in reverse
  order. It does not launch the Snipping Tool home URI. Select rectangular mode
  in the native overlay if Windows retained a different capture mode.
- Keep the agreed R3 workflow: one press opens capture; after the crosshair
  appears, another press starts the region and the next finishes it. Double
  pressing is not required. Pointer movement remains available throughout.
- Physical touchpad press-and-drag can also select the screenshot. Releasing
  its switch releases its mouse button and restores normal mappings. Two-finger
  clicks remain right-click in desktop mode; screenshot selection uses left.
- Separate touchpad and screenshot mouse ownership prevents a touchpad release
  from ending an R3-held drag. Finishing an existing R3 drag bypasses the
  modifier gate so owned input cannot remain held for that reason.
- On Windows, clipboard sequence changes and physical Escape are recovery
  signals, without reading clipboard contents or claiming capture succeeded.
  An unrelated clipboard change may cancel a pending capture safely. A short
  physical Escape can be missed between polls; other recovery paths still apply.
- Other mapped app/edit commands and L2/R2 cancel a pending screenshot before
  performing their action. L3 remains explicit cancel. Selection also has a
  30-second deadline, refreshed when a drag starts. Cancellation and timeout
  send Escape before mouse-up; physical Escape is not injected a second time.
- Disconnect, disable and close retain cleanup and retry failed releases. A
  held input stays owned until its release succeeds. Reconnect/cancel requires
  neutral controls, including lifting fingers, before rearming.
- Add rotating local diagnostics at .runtime/rosense.log (256 KB plus two
  backups). Logs record state transitions, ownership counts and error traces;
  they do not record clipboard contents, dictated text or touch coordinates.
  Logs are ignored by Git. The HUD states how to cancel and rearm.
- Both repositories share these state-machine fixes. macOS keeps its native
  Control+Command+Shift+4 shortcut; the clipboard/Escape observer is Windows-only.
  Mac recovery also includes L3, ordinary commands and the deadline.

## Full mapping audit

All rows have automated engine coverage. SDL report-to-action integration tests
cover every assigned digital button, triggers, stick axes and touch contacts.
The native DLL enum audit performs no controller opening or simulated input.

| Input | Intended action checked |
| --- | --- |
| Trackpad switch | Left click/held drag; two contacts select right-click in desktop mode; four repeated clicks do not disable mappings |
| One/two contact gestures | Pointer, left/right tap, two-axis pan and pinch; contact changes reset baselines |
| R3 | Single-press capture, R3 region start/finish or physical touchpad drag; L3 cancellation and recovery |
| L3 | Escape/cancel and owned-input release; visible Stop helper for a verified foreground ChatGPT session in idle mode |
| R2 | Configured provider hold/toggle and optional double-press; default Wispr native hands-free behavior retained |
| L2 | Hold native app switcher, repeat Tab through windows, release modifier to select; L3 cancels |
| Cross/Circle | Enter edge; Backspace edge and timed repeat |
| Square/Triangle | Ctrl+C/Ctrl+V on Windows; Command equivalents on Mac |
| L1/R1 | Focus/open configured ChatGPT/Claude targets |
| D-pad up/down/left | Focus existing browser/Outlook/Explorer or Finder; existing-browser focus does not launch a tab |
| D-pad right | One press minimizes after 600 ms; three within that interval normally close the original target if still valid |
| Left stick | Vertical scroll, speed increases with tilt; horizontal axis remains visual only |
| Right stick | Pointer with deadzone/acceleration, also during capture |
| Other buttons | PS/Create/Options/mute/Edge extra buttons remain unassigned |

## Validation and limits

Five targeted regression tests failed on fa20acd before repair. All pass after
repair. The full local suite now has 174 passing tests on Windows, including
ownership-release errors/retries, external completion/cancellation, timeout,
modifier-held drag finish, app switching and preservation of dictation behavior.
The adapter tests intercept SendInput rather than sending desktop input.

Why prior tests missed it: screenshot launch tests asserted the URI string,
not a new capture result; touchpad click tests ran in IDLE; one screenshot test
explicitly prohibited touchpad release of an R3-owned selection, without separate
coverage for touchpad-owned selection. There was no regression test chaining
capture, repeated physical clicks and later app/edit commands. These gaps are
now covered without changing the valid R3 ownership rule.

No desktop automation, native capture launch, Bluetooth interaction, actual
ChatGPT generation stop or Mac hardware validation was performed for this fix.
The user's exact physical sequence cannot be proven retrospectively because the
old build had no persistent input-state/error log. A mapping-state lockout is
reproduced; any separate SDL transport failure or runtime exception would need
the new log if the problem recurs. An already running process must be restarted
to load the changed source.

## User verification after restarting Launch.bat

1. Enable productivity mode, lift fingers and release controls; wait for READY.
   Click the touchpad four times over a harmless target, then try Cross, Copy
   and browser focus. Try click-and-drag and a two-finger right-click.
2. Press R3 once. Confirm the native capture overlay/crosshair opens directly.
   Move to the first corner, press R3, move to the opposite corner and press R3
   again. Paste into a suitable app with Triangle. Repeat using touchpad
   press-and-drag instead of the two corner presses.
3. Press R3 then L3 to cancel. Try R3 then the browser button to abandon capture
   and focus the existing browser. Buttons should work immediately. A capture
   left untouched for 30 seconds should return to desktop controls.
4. Verify R2 hold/release and Wispr double-press, L2 held cycling, minimize/triple
   close on a disposable window, and controller disconnect/reconnect. Close
   RoSense while R2 or a drag is held; no simulated input should remain held.
   Use the same checks on Mac when available.

If a failure recurs, record the HUD's activity/READY state and the approximate
time, then provide .runtime/rosense.log. Do not reset or delete the log first.

## Primary references checked

- [SDL 3.4.20 gamepad enum](https://github.com/libsdl-org/SDL/blob/release-3.4.20/include/SDL3/SDL_gamepad.h)
- [SDL PS5 HID mapping](https://github.com/libsdl-org/SDL/blob/release-3.4.20/src/joystick/SDL_gamepad.c)
- [Microsoft capture shortcut](https://support.microsoft.com/en-us/accessibility/windows/keyboard-shortcuts-in-windows)
- [Microsoft Snipping Tool protocol](https://learn.microsoft.com/en-us/windows/apps/develop/launch/launch-snipping-tool)
- [Clipboard sequence API](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getclipboardsequencenumber)
