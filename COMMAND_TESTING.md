# Command-mode manual test guide

> Surfshark connection is **known failing / experimental** in the author's latest
> test: Denver reaches search, but does not connect. The steps below describe
> intended acceptance behavior, not a passing result. Mac is an early, roughly
> tested beta. See [the public user manual](USER_GUIDE.md).

This is a command-mode test build with hardware validation still in progress. Automated
checks cover simulated input, parser/actions, focus guards, sessions and cleanup.
They do not validate physical controller, Wispr or Surfshark behavior. No desktop
actions were automatically executed during development.

## 1. Restart and verify ordinary dictation

1. Stop external Wispr hands-free and close the existing RoSense window normally.
   The running app has not been restarted for you.
2. Double-click `D:\Projects\Rosense\Launch.bat`, approve the normal administrator
   prompt, enable productivity mode, connect and release the controller. Dependencies
   are already installed here. Another Windows checkout needs Setup.bat first.
3. Focus a harmless Notepad document. Hold **R2**, say “this is ordinary dictation”,
   release R2. It should type into Notepad without executing commands. Your R2
   hands-free setting should still work; stop hands-free before command tests.
4. Tap **Create**, the small button left of the touchpad: previous app/window.
   Hold: cycle through multiple apps/windows. Release: select. L2 no longer
   switches apps. PS/Options have no new RoSense assignments.

## 2. Test the executor without speech

1. Click **Commands** in RoSense. It should open the private command window without
   activating Wispr. Click inside its text box if Windows refuses foreground.
2. Type `Open Notepad`, click **Preview typed command**. Expect “Open or focus app:
   Notepad”, with no action yet.
3. Click **Run typed command**. Notepad should open/focus. The dashboard should
   report an activation request or a specific focus/launch problem.
4. Reopen Commands and preview/run `Open Edge and go to history`. Expect Edge's
   full History page. Remain connected and neutral/armed for Run to execute.

If typed tests fail, report that first: it isolates discovery/focus/desktop actions
from speech capture. Return in the command box never submits or executes.

## 3. First spoken command

1. Open **Commands → Settings**. Match the shortcut to Wispr's **normal hold-to-talk**:
   Ctrl+Win by default on Windows; Control+Option on Mac. This is separate from
   R2 preferences. Wispr Command Mode beta is not needed.
2. Cancel the panel, release controls, focus Notepad.
3. Quickly squeeze/release L2, then squeeze it again. First squeeze under 250 ms;
   second begins within 400 ms of release. Release the second squeeze too.
4. Wait for **Listening** and its sound. Say **“Open Notepad”**.
5. Press/release L2 once. Expect “Waiting for Wispr transcription”. Stay in this
   window until the transcript arrives and the action completes.
6. Notepad should receive focus. The phrase should not be inserted into the
   original Notepad document. Release controls; normal mappings should resume.

No Listening: note the dashboard error. Listening but no Wispr recording: check
the shortcut. Recording but no text in the private box: report the transcript
handoff failure; don't keep trying inside a sensitive document. Blank input times
out without executing. Don't speak until Listening appears.

## 4. Browser commands

For each: double-L2 → wait for Listening → speak → single-L2 to finish.

| Say | Expected result |
| --- | --- |
| Open Edge | Focus existing Edge; launch if closed. RoSense does not explicitly request an extra tab. |
| Open Edge and go to history | Show full History in a tab. |
| Open a new tab in the same browser | Add a tab to the browser window you started in, not a new browser window. |
| Search for electric cars | Add a Google results tab in that browser; use default/configured browser if started elsewhere. |
| Duplicate this tab | Duplicate the original tab in Windows Edge. Other browsers report unsupported. |

Open two Edge windows, focus the second and issue the new-tab command. The second
should gain a tab. Closing the original window during capture should produce a
focus problem rather than type into an unrelated app. In Settings choose a browser
name such as `Microsoft Edge` if automatic default detection is unavailable.

## 5. Office and file aliases

| Say | Expected result |
| --- | --- |
| Open Word | Activate installed desktop Word. |
| New Word document | Request a blank Word document. |
| Open a Word document | Same blank-document request. |
| New Excel workbook | Request a blank Excel workbook. |
| Open an Excel sheet | Same blank-workbook request. |

Cold-start Office, sign-in screens and first-run dialogs may require your attention.
If no blank document appears, repeat as a typed test and report whether the app
opened and whether a dialog blocked it. Save prompts are not dismissed.

Add file alias `budget` in Commands → Settings and choose a harmless spreadsheet.
Say **“Open file budget”**. It should open that file. An unknown alias should
report an error without opening anything. Restart RoSense and repeat to verify
persistence. Selected paths stay local, outside Git.

### Notepad tabs and separate windows (2026-12-02 revision)

Close/reopen RoSense to load the revision. Use the usual double-L2 → Listening →
speak → single-L2 sequence, or preview/run the typed command first.

| Say | Expected result |
| --- | --- |
| Open Notepad | Open/focus Notepad, without requesting another blank tab/window. |
| Open a new tab in Notepad | Add one blank tab to Notepad using Ctrl+N. Existing text remains. |
| Open a new window in Notepad | Open a separate Notepad window using Ctrl+Shift+N. |
| Open Notepad in a new window | Same explicit separate-window command. |
| New Notepad tab | Same explicit blank-tab command. |
| Open a new tab | If you began recording from Notepad, add a tab to that original Notepad window. If you began in a browser, add a browser tab. |
| Open a new tab in the same browser | Explicit browser action, even if Notepad was originally focused. |

To check targeting, open two Notepad windows, focus the second and say “Open a
new tab in Notepad”. Only the second should gain a tab. Then test the new-window
phrase and check that it creates a third separate window. No existing document
should be overwritten. Modern Windows Notepad is required for tabs; a legacy
version may open a document window instead. The shortcut result still needs
your physical test. On Mac use TextEdit equivalents; the New Tab menu currently
requires English menu labels and Accessibility/System Events permission.

## 6. Newly installed applications/games

Say **“Open NAME”** using an installed app's exact Start-menu name. A miss refreshes
the catalogue automatically. You can also use Settings → Refresh apps and see
its count in Settings. For portable apps/games add an application alias and
select an exe or launcher-created lnk shortcut; say **“Open ALIAS”**. Game sign-in,
updates and launcher behavior remain with Steam/Epic/the game. No in-game controls
are inferred. Unknown/ambiguous names should error, never open a similar guess.

## 7. Surfshark — experimental, test last

1. Open Surfshark, sign in and go to Locations. First test **“Open Surfshark”**.
2. Use an exact available location, e.g. **“Connect to Denver”** or
   **“Connect to Denver on Surfshark”** if
   Denver is displayed. The adapter needs accessible Search/result controls.
3. Inspect Surfshark itself for the desired connected location. RoSense reports
   success only if accessible status and location both match.
4. Say **“Disconnect Surfshark”**, then check the actual app status again.

“Denbo” is not guessed to mean Denver or Denmark. You can add a location alias
mapping a spoken name to Surfshark's exact label. UI versions/languages may expose
different controls: report lookup failures rather than repeatedly retrying. After
a verification timeout, the VPN may still have changed; inspect Surfshark. Mac
can open Surfshark but location control is unsupported in this build.

If location selection is unavailable, try **“Connect Surfshark”**. This invokes
the configured Quick-connect button rather than searching for a city. Set its
preferred location once in Surfshark's own Settings → VPN settings → Quick-connect.
If Surfshark already reports connected, the command leaves that connection alone.
It must not claim Denver was selected merely because Quick-connect succeeded.
Specific-location failures never silently switch to Quick-connect. Read the
RoSense dashboard/command status if nothing appears to happen.

### Country/city result-row fix

Restart RoSense to load this revision. With Surfshark visible, use the usual L2
command sequence and say **“Connect to Denver”**. Expected sequence:

1. The search field receives Denver.
2. RoSense resolves the Denver label under United States, including layouts where
   the label is a child of the row rather than a button named Denver.
3. It invokes the accessible result or clicks the label using its current bounds.
   The pointer may move onto Denver. It should not click the favorite star.
4. Surfshark should begin connecting. Check its actual connected location.
5. RoSense reports success only when status and connected-location text agree;
   a Denver label remaining in the results is not connection proof.

Keep Surfshark unobscured and release physical mouse buttons while testing. A
covered label, changed focus, missing bounds or ambiguous destinations stop the
click. Disconnect/reconnect the controller and verify no mouse button remains
held after cancelling. The new click path is tested with mocked controls/input;
live behavior remains your manual test. If it still stops at search, copy the
result/error shown on the RoSense dashboard so the next check can target that step.

Surfshark's supported manual WireGuard profiles are another future option,
requiring separate authenticated setup. They were only researched; no profiles,
credentials, clients, network settings or services were changed by this update.

## 8. Cancellation, accidents and exit

| Test | Expected result |
| --- | --- |
| One idle L2 tap, then wait | No command window/recording. |
| Hold L2 several seconds | No pressure-only activation. |
| Two taps more than 400 ms apart | No activation. |
| L3 while listening | Release mic shortcut, invalidate command, keep discard-only private buffer up to 15 seconds. No app launch. |
| L3 while waiting for transcript | Late text never executes. Stay in discard window until it clears before further dictation. |
| Say “delete all files” | Unsupported command; no action. |
| Speak nothing, then L2 | Blank transcript times out; nothing launches. |
| R2 / Cross / Create during command | No competing dictation, Enter or app switching. |
| Disconnect during recording | Release owned keys, invalidate work, close helper. Reconnect requires neutral controls. |
| Disable during recording | Release owned keys and close helper. |
| Close normally | No continuing controller mappings/helper. End external Flow recording first. |
| Change focus during action | Stop follow-up keys and report focus change. Already accepted app/VPN requests cannot be undone. |

Wispr is external: cancellation cannot retract text it has already chosen to insert.
The discard window and Escape request reduce risk but need live testing. Do not
switch to another document while a transcript is pending. A forced kill bypasses
normal cleanup and is not a substitute for graceful-close tests.

## 9. Regression check and feedback

Recheck R2 hold/hands-free, touchpad click/drag/tap/pinch, left-stick scroll,
right-stick pointer, L1 ChatGPT/R1 Claude, screenshots, face-button copy/paste and
D-pad app/window actions. Open Task Manager and verify administrator-launch
navigation still works; the helper does not replace mapper permissions.

Mac: run Setup.command / Launch.command and grant Accessibility. System Events
process queries may also request Automation permission. Command controls match
Windows. The author has only roughly tested Mac; native actions need much more
feature-by-feature verification across Mac models and OS versions.

Report: harmless test phrase, voice or typed, whether Listening appeared, whether
text reached the private box, dashboard result, actual app behavior. Do not send
sensitive transcripts or full local settings. The Windows and Mac repositories
share the same source; native behavior still needs the manual checks above.
