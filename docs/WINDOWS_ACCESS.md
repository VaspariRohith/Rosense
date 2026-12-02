# Task Manager access and native ChatGPT launch

Updated 2026-12-01.

This file retains implementation/history notes. For current public setup,
feature status and validation, use [USER_GUIDE.md](USER_GUIDE.md) and
[RELEASE_AUDIT.md](RELEASE_AUDIT.md); older test counts below are historical.

## Task Manager and administrator windows

Windows restricts SendInput to processes at the same or a lower integrity level.
An ordinary RoSense process therefore cannot control an elevated Task Manager.
Starting a normal process at login does not change that permission boundary.
The previous polling error handler could also disable all productivity input
after an input injection failure.

The default `Launch.bat` now requests administrator access through the normal
Windows consent prompt. Close an existing RoSense instance first, reopen it and
approve the prompt. The dashboard identifies **Windows · Administrator** when
the elevated application is running. Enable productivity mode as usual.

`Launch-Standard.bat` runs without administrator access. In this mode RoSense
detects protected foreground windows, shows **PAUSED**, and resumes after focus
returns to a permitted window and the controller is neutral. It does not turn
off productivity mode just because focus crossed a permission boundary. Failed
key/button releases remain tracked and are retried when access returns, even
if the controller disconnected meanwhile. This cannot make ordinary input
work inside a protected window; use the administrator launch for Task Manager.

The integrity check reads native process-token metadata. It does not capture
screen contents or inspect typed/clipboard text. It caches the target result
until the foreground window/process changes. Polling also handles the race
where focus changes between the permission check and SendInput.

This implementation does not disable UAC, alter Windows security policy, grant
UIAccess, or control the secure desktop. Approve Windows consent prompts with
your physical keyboard/mouse. If another account is required to approve an
administrator request, its installed Store apps may differ from yours.

## Optional start at sign-in

Run `StartWithWindows.bat` once and approve the administrator request. It
registers one scheduled task named `RoSense-<your Windows SID>` for the current
user, with an interactive logon trigger and highest available privileges.
The window opens at sign-in, and **productivity mode starts disabled**. There
is no service, restart watcher or automatic relaunch after you close RoSense.
The task has no execution time limit and is allowed on battery power.

Run `StopStartingWithWindows.bat` to remove that registration. Removing startup
does not kill an already open app. To inspect without making a change:

```powershell
powershell.exe -NoProfile -File .\Startup.ps1 -Action Status
powershell.exe -NoProfile -File .\Startup.ps1 -Action Preview
```

The installer refuses cross-account registration after elevation. It starts no
app during installation and changes no global execution-policy or UAC setting.
If you move the project or Python interpreter, rerun setup and the startup
installer so the registered paths match. Startup installation requires Windows
approval and was not performed automatically during development.

## L1: prefer the installed ChatGPT app

Two defects caused the web launch. Discovery excluded any app ID containing
`Codex`, even though this machine's registered **ChatGPT** application has
`OpenAI.Codex_2p2nqsd0c76g0!App` as its ID. Its package manifest confirms display
name ChatGPT and executable `app/ChatGPT.exe`. Discovery also ran only when
`local_settings.json` was absent, leaving the saved web fallback unchanged.

Discovery now runs once on every app startup, outside the controller poll. It
uses exact registered app display names, accepts the verified ChatGPT entry,
and migrates generated web fallbacks to the registered AppsFolder target.
Explicit custom executable/URL targets are preserved. Generated targets can
refresh when registrations change; discovery failure does not erase settings.
Preferences are saved atomically. This machine's local target has been updated.

When a native ChatGPT target is configured, L1 matches the desktop process
rather than any browser tab titled ChatGPT. It restores/focuses the installed
app if open, or launches its registered app ID if closed. A focus denial reports
that condition and does not open a duplicate. With no native app registered,
the default web fallback is retained. Mac keeps its installed `.app` activation
path; Windows elevation and scheduled tasks do not apply to Mac.

## Validation

- 197 local tests pass. Added regression coverage includes saved-settings
  migration, the Codex-named ChatGPT registration, native cold-launch dispatch,
  browser-tab exclusion, restore/focus, custom targets, integrity boundaries,
  pause/resume, deferred releases after disconnect, focus races, declined UAC,
  single-instance handoff and the explicit standard-mode launch.
- A Windows-only test previews the startup plan and constructs native Task
  Scheduler CIM objects without registering/running/removing a task. Native
  read-only checks confirmed the development process is medium integrity
  (`0x2000`) and the permission observer works on this Windows installation.
- No desktop automation, actual elevated app launch, UAC interaction, real
  Task Manager input or cold launch of ChatGPT was performed. Verify those
  after reopening RoSense. Check Task Manager pointer/clicks, then L1 with
  ChatGPT closed, open and minimized, including with a ChatGPT browser tab open.

## Primary references

- [SendInput and UIPI restrictions](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput)
- [Task Scheduler security contexts](https://learn.microsoft.com/en-us/windows/win32/taskschd/security-contexts-for-running-tasks)
- [Process token information](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-gettokeninformation)
