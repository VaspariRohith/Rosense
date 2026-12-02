# Community-preview readiness review

Date: 2026-12-02. Scope: the shared Windows/Mac source, installers/launchers,
controller/input lifecycle, command/provider boundaries, CI/synchronization,
public documentation, assets and repository exclusions.

**Release status:** Windows community preview; Mac early beta, only roughly
author-tested. **Surfshark automatic connection remains known unreliable:** the
author's latest attempt searches for Denver but still does not connect. It is
not presented as a working VPN feature. A passing automated test is not a claim
of physical-controller, MacBook or installed-app validation.

## Review outcomes

| Area | Outcome |
| --- | --- |
| Public first-run documentation | READMEs rewritten for new users, with a complete user manual, every controller input, UI/settings explanations and command vocabulary. Stale 51-test claims removed. |
| Beta/feature labeling | Mac UI/README explicitly marked beta. Command panel and command previews label Surfshark experimental. User's latest failed connection test recorded. |
| New-install bootstrap | Two clean source snapshots tested in separate new Python environments on Windows. Both ran the actual setup script, dependency installation/imports, 285 tests, compilation and pinned SDL version check successfully. |
| Installer portability | Fixed a reproduced clean PowerShell failure where Get-FileHash/Expand-Archive were unavailable: use .NET SHA-256/ZIP APIs. Virtual environments excluded from recursive source compilation. |
| Unicode paths | UTF-8 launcher/config paths and ASCII-safe JSON interpreter discovery added. Batch tests use harmless stubs. An additional full bootstrap from a Unicode path passed, including UTF-8 startup-preview verification without task registration. |
| Official runtime pins | Windows archive/DLL hashes and SDL 3.4.20 load/version verified during fresh bootstrap. Official Mac DMG downloaded and matched its pinned SHA-256. Mac installation/runtime is separately covered by CI and still needs real-device testing. |
| Controller and cleanup code | Engine/adapters, neutral gating, disconnect/disable/close and command-helper ownership reviewed with automated regression coverage. Live/forced-kill/permission-edge behavior still has documented limits. |
| Voice/command boundary | R2 text and L2 command paths separated; supported vocabulary and aliases documented. No extra LLM/audio recorder. External provider processing cannot be guaranteed cancelled. |
| Surfshark | Search/activation/status code reviewed; no more speculative fixes added after the user's latest failure. Known failing/beta status is public. No VPN/network settings or services changed by this review. |
| Repository privacy/assets | Reviewed tracked/candidate content and credential patterns. Local settings, environments, runtimes, logs and cached photos excluded. Screenshots use the built-in illustration and default/mock state. |
| Images | Three actual RoSense-only UI captures inspected: Controller, Preferences, Commands. No desktop/private data, physical controller or dictation used. Original generated button icons accompany the map. |
| CI and synchronization | Both OS jobs bootstrap dependencies/runtime and run checks; Mac shell scripts syntax-checked. Scheduled sync installs requirements before its tests. Check current GitHub Actions results rather than treating historical runs as current. |
| Community feedback | Contribution guide, GitHub feedback form and an unposted Reddit draft added. Bugs and successful setups are both requested, particularly for Mac. |

## Fresh-checkout verification details

The reviewed working source was reconstructed into clean Windows and Mac-source
folders, each with a new `.venv` and no copied personal configuration, runtime,
artwork cache or existing environment. Both bootstraps were executed **on Windows**:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1 `
  -Python ".\.venv\Scripts\python.exe" -SkipArtwork -SkipControllerCheck
```

Each installed/imported Pillow, pywinauto and pythoncom, passed 285 tests and
compiled source, and downloaded/verified the official Windows SDL runtime.
`pip check` passed. Controller initialization was deliberately skipped; SDL was
loaded only to verify its version. This does not replace macOS installation or
physical testing. The Mac CI job runs `python setup_macos.py --skip-artwork` on
a Mac runner, also without a controller.

A third isolated installation from a Unicode path passed the same bootstrap.
That check caught and fixed a test fixture's default encoding and confirmed the
startup-preview JSON preserves the interpreter path. It constructed Task
Scheduler definitions only, without registering or running a task.

The documentation renderer is reproducible on Windows with
`python tools/render_manual.py`. It captures only its own invisible/no-activate
preview HWND, uses mocked input/app adapters, and has no full-desktop fallback.
Screenshots and all relative documentation image/file links were checked.

## Open limits for testers

- Surfshark city connection still fails; Quick-connect/disconnect are unverified.
  Use Surfshark manually and inspect its actual state.
- Mac needs much broader installation, permissions, app focus, gestures,
  dictation, screenshot, multiple-monitor and cleanup testing. Expect bugs.
- Edge extras have no mappings; hardware coverage is limited. Native game/Steam
  interactions and Bluetooth behavior vary. A controller power-cycle may be needed.
- App versions, dialogs, accessible controls, English TextEdit menus and OS
  foreground restrictions can prevent commands. This is not a universal UI agent.
- External transcription can finish after cancellation. Forced termination and
  OS permission boundaries can interrupt input cleanup.
- No signed standalone installer/application bundle is included. Dependency and
  artwork downloads need internet during setup; provider requirements are separate.

This report records a source/bootstrap/documentation review and its actual
checks, not a certification that all native behaviors work. Use the
[user manual](USER_GUIDE.md), [manual test checklist](COMMAND_TESTING.md) and
[feedback guide](CONTRIBUTING.md) when trying the community preview.

## First public CI follow-up

The new native Mac bootstrap check exposed an existing installer assumption: it
searched every `SDL3.framework` in the DMG and expected exactly one. SDL ships
multiple Apple-platform slices in `SDL3.xcframework`. Setup now selects the
`macos-arm64_x86_64` universal desktop slice explicitly and checks its binary.
Two regression tests cover selection among multiple platforms and rejection of
a missing Mac binary. The suite now contains 287 tests.

The upstream layout is documented in [SDL's pinned release workflow](https://github.com/libsdl-org/SDL/blob/release-3.4.20/.github/workflows/release.yml).
Native CI is rerun after this fix; current job results remain the source of truth.

The Mac rerun also exposed a test-only socket deadlock: an oversized-message
fixture wrote 40 KB to a blocking socketpair before allowing its reader to run.
macOS has a smaller socketpair buffer than the Windows test environment. The
fixture now interleaves bounded writes and reads, with a writer timeout. The
production transport was already nonblocking. CI has a ten-minute job limit
and lets the two OS results finish independently.

Four command-lifecycle fixtures also assumed the Windows Ctrl+Win default on
Mac, where Win is correctly rejected. They now use the platform's real default
(Ctrl+Option on Mac) and verify ownership and reverse release for those keys.
The lifecycle fixtures are checked locally with both platform defaults before
the native CI rerun.
