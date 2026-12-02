# RoSense for Mac

This source package supports Apple silicon and Intel Macs using the same
controller engine and mappings as the Windows version. macOS integration is
prepared for testing. It has not been run on a MacBook.

## First run

1. Install a current 64-bit Python 3.12+ from https://www.python.org/downloads/macos/.
   The python.org installer includes Tcl/Tk. If using Homebrew, install the
   matching python-tk formula as well.
2. Extract the complete folder into a writable location on your Mac.
3. Open Terminal in that folder and run `bash Setup.command`. Setup downloads
   the official universal SDL 3.4.20 framework and verifies its SHA-256.
4. Run `bash Launch.command`. Grant Accessibility to the launching
   Terminal/Python under System Settings > Privacy & Security, then restart.
   macOS may also request permission to use the controller. Approve it if shown.
5. Pair DualSense in macOS Bluetooth settings, disconnect USB, enable
   productivity mode, center both sticks and release buttons/touch contacts.

Choose Control+Option as Wispr Flow's push-to-talk shortcut to match this
build's default, or select Fn in RoSense and verify that Flow accepts it.
Synthetic Fn recognition and native hands-free timing need Mac testing.

The **Preferences → Dictation** card also supports Custom application and two
activation methods. Hold-to-talk can optionally enable native double-press or
a separate hands-free shortcut. Custom hands-free starts unchecked. Start/stop
mode sends one pulse per R2 press using the provider's compatible toggle binding
and hides the hold-only options. Preferences save per provider in
`dictation_settings.macos.json`, excluded from Git. Existing Wispr Flow defaults
are preserved. See [DICTATION.md](DICTATION.md) for behavior and cleanup limits.

## Interface & appearance

The Mac source includes the same dashboard, live DualSense/Edge view, Preferences
tab, automatic model identification, and 45-template finish catalog. Each model
remembers its own selected finish. All standard controls retain the existing
productivity mappings on Edge. Additional Edge controls have no new assignments.
Face buttons have colored depressed surfaces, stick caps follow both axes,
L3/R3 compress/tint, and L1/R1 visibly depress. All 45 skins now use one complete
front-facing controller, with touch and controls directly on its artwork. No
reference photos or separate control diagrams remain. Both Astro Bot variants
exclude mascots/packaging. Camera-specific calibration keeps controls aligned.
The same feedback runs on Windows and macOS.
Two-finger pinch is enabled by default and uses Command+Plus/Minus to zoom in
supporting apps. Move fingers apart to zoom in and together to zoom out. Lift
both fingers between zooming and scrolling. Preferences offers a pinch toggle
and sensitivity slider. This is stepped application zoom, not native continuous
trackpad magnification, and still needs testing on the MacBook.
Setup installs Pillow 13.0.0 and caches optional product artwork from attributed
PlayStation and retailer sources. Reviewed vector silhouettes prepare local
controller cutouts without adding runtime dependencies. Cached images work offline. The built-in illustration
remains available if downloading fails. Sources and attribution are in
[ARTWORK.md](ARTWORK.md). Photos and locally generated photo icons are excluded
from the source archive and repositories.

The selected finish is remembered per model and installation. Shell color and current LED
RGB are not detected automatically. Choose the finish again when changing to
a different physical controller. Product-photo lighting does not show live LED
telemetry. The window icon uses the selected photograph when available. Actual
Mac window/Dock behavior and Retina layout still require MacBook testing.
Edge hardware has not been tested on either platform. The catalog's complete
source list and unavailable archived editions are documented in ARTWORK.md.

## Mac mappings

The controller assignments match Windows. Square uses Command+C, Triangle
uses Command+V, and D-pad Left opens Finder. Hold L2 to open Command+Tab
and cycle through running apps. Release L2 to select the highlighted app.
One R3 press invokes Control+Command+Shift+4 for a rectangular screenshot
to the clipboard. After the crosshair appears, R3 starts the selection and
R3 finishes it. Triangle pastes into the focused destination. Physical touchpad
press-and-drag also selects a region. L3 cancels; app/edit buttons and L2/R2
abandon capture before their action. A 30-second deadline restores mappings
when capture is left pending. See [the input RCA and mapping audit](INPUT_RCA.md).
Local diagnostics save in `.runtime/rosense.log`. Lift fingers and release
controls after cancel or reconnect to rearm.
Press L3 to cancel or recover from a manually dismissed overlay.

L1 and R1 activate installed ChatGPT and Claude apps under /Applications or
~/Applications. If absent, they open the corresponding website. Outlook falls
back to Outlook on the web. D-pad Up activates the default browser application. If its identity cannot
be resolved, configure its application name in the settings file.
Targets and gesture timing are editable in local_settings.macos.json.

Closing or disabling RoSense releases owned inputs and closes SDL. End any
Flow hands-free session first. The app cannot guarantee that external Flow
processing will discard text after Escape. Verify cancellation on the Mac.

## Updating both repositories

The public repositories are Rosense and Rosense-Mac under VaspariRohith.
They contain the same cross-platform source. Once published and GitHub Actions
is enabled, each repository periodically merges committed and pushed changes
from its counterpart and runs its tests before pushing the result.
The schedules are staggered, approximately every 30 minutes per repository.
GitHub can delay schedules. Conflicts and test failures stop synchronization
and appear as failed workflow runs for review. History is preserved by merges.

Use Git to commit and push changes from either computer. Updating a repository
does not replace the running application or update uncommitted local edits.
For a clean clone on the Mac, run `bash Update.command`, then restart RoSense.
For a ZIP installation, replace it with a new source package when needed.
Both repositories contain the shared source and synchronization workflow.
Check their Actions pages for the latest synchronization outcome.

## Validation

51 tests passed on Windows, including five mocked CoreGraphics/Mac policy
checks. GitHub CI also passed on Windows and macOS. Windows UI/configuration
smoke tests passed. Real MacBook installation,
Accessibility approval, Bluetooth, pointer and drag behavior, screenshot
clipboard capture, multiple displays, application activation, and Wispr Flow
are NOT TESTED on the MacBook.

Run tests from this folder with `python3 -m unittest discover -s tests -v`.

Apple documents rectangle capture and the Control modifier for clipboard
capture at https://support.apple.com/en-us/102646.
SDL is a separate dependency under its zlib license. Its official release is
https://github.com/libsdl-org/SDL/releases/tag/release-3.4.20.

## D-pad Right window controls

A single press minimizes with Command+M after a 600 ms recognition window.
Three presses within that total window request a normal app quit with
Command+Q. Each press requires a release. Native save prompts still apply.
The original foreground app is checked before acting, and a focus change
cancels the pending gesture. This mapping uses the shared engine on both OSes.
The new window controls passed automated tests on Windows, including mocked
Mac shortcuts. Physical MacBook behavior needs verification.

Windows-specific administrator launch, permission-boundary recovery and optional
sign-in tasks are documented in [WINDOWS_ACCESS.md](WINDOWS_ACCESS.md). Mac
continues using Accessibility permission and its native installed-app launcher;
it does not request Windows-style administrator elevation.
