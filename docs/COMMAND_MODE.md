# Desktop command mode — test build

> **Current community-preview status:** Surfshark location search works in the
> author's test, but connecting to Denver still fails after the latest changes.
> Connection/disconnection commands remain experimental and unreliable. Mac has
> only rough beta testing; native actions need broader validation. For everyday
> instructions and all buttons, start with [USER_GUIDE.md](USER_GUIDE.md).

Wispr Flow supplies normal transcription to a private RoSense text buffer.
Python rules parse it and run predefined desktop actions. No LLM, extra speech
model, audio recorder or Wispr Command Mode beta is needed. Core app launches and
browser commands are user-tested. The latest Surfshark activation path and native
Mac actions still require manual verification.

## Controls and recording

| Input | Behavior |
| --- | --- |
| L2 double-tap | Enter command capture. Two distinct squeezes, with release between them. First squeeze at most 250 ms; second squeeze starts within 400 ms of release. Existing trigger thresholds apply. |
| Next L2 press | Stop recording, wait for the transcript, then execute one supported command. |
| L3 | Cancel capture or pending action steps. Release controls to rearm. |
| Create | Small button left of the touchpad. Tap for previous app/window; hold to cycle; release to select. |
| R2 | Existing ordinary dictation and provider-specific hands-free preferences. Never parsed as desktop commands. |
| PS / Options | No new assignments. |

A single idle L2 press or continuous pressure does nothing. Wait for the
Listening message and sound before speaking. Other controller mappings are
suppressed during command capture/action execution. Stop external Wispr
hands-free before a command; RoSense cannot read Wispr's microphone state.

After stopping, stay in the command box while transcription finishes. Text must
remain stable for 0.5 seconds after release before execution. Listening expires
after 30 seconds; blank transcription expires after 15 seconds. Actions have a
separate bounded timeout. Unexpected focus changes cancel capture or stop
follow-up input. Command sessions never run arbitrary Python or shell commands.

## Supported commands

| Say | Result |
| --- | --- |
| Open Notepad / Launch Surfshark / Start ChatGPT | Resolve installed app, focus an identified existing window or request launch. No browser fallback for a missing app. |
| Open a new tab in Notepad / New Notepad tab | Focus Notepad and send Ctrl+N for a blank tab. |
| Open a new window in Notepad / Open Notepad in a new window | Focus Notepad and send Ctrl+Shift+N for a separate window. |
| Open Edge / Open Chrome | Activate browser without explicitly requesting another tab. |
| Open browser | Reuse the original browser window if identifiable, otherwise activate configured/default browser. |
| Open Edge and go to history | Open Edge's full History page in a tab. Chrome/Brave also use their History pages; Firefox/Safari use their History shortcuts. |
| Open a new tab / Open a new window | Use the Notepad/TextEdit window captured before recording, if applicable; otherwise use the original/default browser. |
| Open a new tab in the same browser | Explicitly target the original/default browser, including when starting from Notepad. |
| Search for electric cars | Add a Google results tab. Text is URL-encoded data. |
| Duplicate this tab | Edge on Windows only; other browsers report unsupported. |
| New Word document / Open a Word document | Activate desktop Word and request a blank document with Ctrl+N / Command+N. |
| New Excel workbook / Open an Excel sheet | Activate desktop Excel and request a blank workbook. |
| Open file budget | Open the document saved under the local alias `budget`. |
| Connect to Denver / Connect to Denver on Surfshark | Experimental Windows location adapter. Surfshark is the only supported VPN, so the app suffix is optional. Requires an exact displayed name or saved alias. |
| Connect Surfshark / Surfshark quick connect | Invoke its configured Quick-connect button. If already connected, keep the connection. Does not claim a specific destination. |
| Disconnect Surfshark | Experimental Windows adapter that checks resulting status. |

`Open Word` only activates Word; `New Word document` requests a new document.
Existing files require explicit aliases, not a search of private folders. Enabled
file types: docx/xlsx/doc/xls/txt/pdf/csv/pptx. There is no universal UI agent,
automatic form filling, chat submission or destructive file command.

Notepad tab/window phrases previously fell through to the generic app-name
lookup, and the short “Connect to Denver” phrase was not recognized. Both parser
gaps are corrected in the 2026-12-02 local revision. Plain “Open Notepad” still
only opens/focuses the application. Bare tab/window commands now recognize the
original supported editor, without guessing controls in other applications.

On Mac, Notepad commands map to TextEdit; “Open a new tab in TextEdit” and
“Open a new window in TextEdit” are also accepted. A separate TextEdit window
uses Option+Command+N to override the OS tab preference. New Tab invokes its
English File → New Tab menu, never Command+T (which opens fonts in TextEdit).
That menu must be available; other language layouts report a limitation.
Legacy Windows Notepad versions without tabs cannot provide a tab via Ctrl+N.

## Settings, aliases and new applications

The dashboard **Commands** button opens a typed-command panel without starting
the microphone. Preview only displays the intended action; **Run typed command**
explicitly executes through the same parser/backend. A connected, armed controller
and enabled productivity mode are required. Return never submits the box.

Open **Commands → Settings** for the command shortcut, default browser name,
application/shortcut aliases, document aliases, VPN location aliases and
**Refresh apps**. Settings save atomically in ignored local
`command_settings.json` / `command_settings.macos.json`. R2 settings are separate.

The command shortcut must match the provider's **normal hold-to-talk** shortcut:
Ctrl+Win by default on Windows, Control+Option on Mac. Toggle-only shortcuts and
Wispr's experimental Command Mode shortcut are unsuitable. R2 custom profiles
and their hands-free opt-ins are unchanged.

App discovery refreshes automatically on a name miss; Refresh apps runs discovery
in a background worker and reports its count in the command panel. Windows uses
Start-menu registrations and known App Paths; Mac uses standard application
folders. Names are exact, ignoring case/extra spaces. Ambiguous names produce an
error, never a fuzzy launch. Portable apps and unregistered games can use exe/lnk
or Mac app-bundle aliases. Launchers and game sign-in remain under user control;
no arbitrary in-game commands are inferred. A game shortcut may hand over to a
different process; follow-up keyboard actions require verified app focus.

## Surfshark limits

The Windows adapter reuses pywinauto's UI Automation names and live bounds,
without screenshot recognition, fixed screen positions or private VPN endpoints.
It requires one named Search field and one unambiguous exact city/country result.
The country/city can be a multiline row or separate text labels. Composite row
and child wrappers at the same place are treated as one destination. The search
field, other-column status labels and row-end favorite controls are excluded.
It waits up to three seconds for search results, prefers a native Invoke action,
and otherwise clicks the exact city label using its current accessibility bounds.
Windows physical-coordinate APIs handle scaling/negative monitor positions; the
click is blocked if another window covers the point, focus changes or the user
holds a mouse button. Down/up are submitted together, with release retry on partial
failure and helper close. The pointer stays over the clicked label.
It verifies
accessible Connected text plus the expected location. Disconnect requires one
Disconnect button and a Not connected/Disconnected result. Search fields may be
identified by their accessible name or automation ID; an accessible Locations
page is selected first if needed. Hidden/disabled controls are excluded. Combined
status labels such as “Connected to United States, Denver” are supported.
UI language/version differences
may make the adapter unavailable. It does not infer success from a click.

Destination verification excludes labels still shown in the search results:
searching for Denver while connected to New York cannot count as a Denver
connection. An explicit Connected to Denver status or the connected-location
panel must identify the destination. UI layouts without readable status report
that verification was unavailable; inspect Surfshark's actual state.

This adapter has not been tested against the installed Surfshark UI. A lookup
failure stops and reports the limitation. A request already accepted by Surfshark
may finish after cancellation; inspect the app before assuming a change was
undone. Mac can open Surfshark, but location control reports unsupported.

Quick-connect is a less complicated alternative because it needs no location
search. Set the preferred target once in Surfshark → Settings → VPN settings →
Quick-connect, then say “Connect Surfshark”. It still needs an accessible button
and a Connected status; a location-specific request never silently falls back to
Quick-connect. The real Surfshark controls remain unverified in development.

For future automation that avoids app UI changes, Surfshark officially supports
manual WireGuard profiles. These require one-time authenticated configuration
and a separate tunnel client. Windows WireGuard documents tunnel services that
can be managed without clicking the app. This route was researched, not installed
or implemented; no VPN credentials, tunnels or services were changed.
References:
https://support.surfshark.com/hc/en-us/articles/360009416914-How-to-set-up-Surfshark-VPN-on-Windows
https://support.surfshark.com/hc/en-us/articles/6586553044498-How-to-set-up-a-manual-WireGuard-connection-on-Windows
https://git.zx2c4.com/wireguard-windows/about/docs/enterprise.md

Notepad shortcut references:
https://learn.microsoft.com/windows-insider/release-notes/apps/notepad
https://learn.microsoft.com/ja-jp/previous-versions/windows-insider/archive/new-in-19H1
https://support.apple.com/en-ie/guide/mac-help/mchla4695cce/mac

## Permissions, lifecycle and dependencies

The mapper owns microphone shortcut keys. A normal-permission helper owns the
private transcript widget and a background action worker. They communicate over
loopback using bounded JSON, random authentication and session IDs, never pickle.
Discovery and app automation do not block controller polling.

On Windows the elevated mapper requests the helper through Explorer's desktop
COM shell. Wispr's target and voice-launched applications remain at normal
permissions. If that launch fails, it reports the problem rather than use an
elevated transcript window. Existing mapper elevation and Task Manager handling
are preserved. Standard launch needs no de-elevation. Mac uses a normal child,
native app/keyboard adapters, Accessibility and potentially System Events
Automation permission. Mac has only rough author testing; these native actions
still need broader feature-by-feature validation.

Cancel invalidates the session before releasing owned keys. Late command results
cannot execute. During voice cancellation the old private text sink remains for
15 seconds, with new captures blocked, to discard delayed output. Escape requests
provider dismissal only while the helper or identified Wispr process has focus.
Stay in that window until it clears before dictating again. This is a bounded
safeguard, not a Wispr transcript/cancellation API: if the external provider keeps
processing after focus changes or shutdown, RoSense cannot guarantee where it
inserts text. Stop external Flow sessions before exit. Live cancellation needs testing.

Disconnect, disable, permission loss, helper failure and normal close cancel
pending work and release engine-owned keys. Disable/close also close IPC; the
helper exits on EOF. Actions check cancellation between steps and release attempted
shortcut keys in finally blocks. Already accepted launches/connections cannot be
rolled back. Unicode typing preserves the clipboard, including screenshots.
No transcripts or app inventories are written to diagnostic logs. Alias settings
deliberately contain selected local paths and are excluded from Git.

The parser/lifecycle use the standard library. Windows installs pywinauto 0.6.9
(BSD-3-Clause), bringing pywin32, comtypes and six for Surfshark; it is imported
only for that action. Upstream source/license: https://github.com/pywinauto/pywinauto.
Existing Pillow/SDL dependencies retain their attribution. No Dragonfly/Caster
code or model was copied: the small vocabulary did not require their full stacks.
The added command layer performs no AI inference/GPU work. Wispr's resource and
network use remain separate. See [COMMAND_TESTING.md](COMMAND_TESTING.md).

## Recovery and foreground handoff

App-action cancellation no longer imposes the voice-transcription guard. A new
voice request is retained for up to five seconds while a previous worker stops.
Voice cancellation retains its 15-second protection and now displays a countdown.
The helper keeps foreground eligibility until target activation, with bounded
focus retries and verification. See [the recovery RCA](COMMAND_RECOVERY_RCA.md)
for evidence, limitations and manual retesting.

## Rapid repeat commands

A completed session immediately allows a fresh L2 double-tap, including when a
finger is resting on the controller. Other held controls stay suppressed until
neutral; disconnect, disable and permission loss still require normal rearming.
Transcript settling is now 0.5 seconds of unchanged text, reset on every update.
Verified foreground settling is 0.15 seconds. A successful result card dismisses
after 0.8 seconds; errors stay visible for five seconds. The cancelled-voice
quarantine and provider double-press protection are unchanged.
