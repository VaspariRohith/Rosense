# Feedback and contributing

RoSense is being shared for practical community/Reddit feedback. Windows is a
community preview. **Mac is an early, roughly tested beta with bugs and incomplete
behaviors. Surfshark connection controls are experimental and currently unreliable.**
Please do not treat this as a fully validated cross-platform release.

## Report a bug or a successful setup

Use the GitHub feedback template and include:

1. Windows/macOS version; for Mac, model/chip and Python/Tk version if known.
2. DualSense or DualSense Edge, Bluetooth or USB, and any other remapper/Steam
   desktop mapping active. Don't include controller serial numbers.
3. Source commit/download date and the launcher used (standard/admin/Mac).
4. Exact harmless button sequence or command phrase, expected behavior and what
   actually happened. Mention the RoSense status/result text.
5. For speech issues, whether typed Preview/Run works and whether transcription
   reached the private box. Name the provider/activation method, not account data.

Redact private documents, account names, paths and transcripts before sharing
screenshots/logs. Local settings can contain selected file paths; do not upload
them wholesale. Never post VPN credentials or WireGuard profiles/private keys.
RoSense's screenshot examples use only its isolated UI, not personal desktops.

Success reports are useful too: state which specific features worked, rather
than "everything works". Mac installation, permissions, tabs/focus, dictation,
screenshots, Bluetooth and cleanup particularly need detailed testing.

## Develop locally

Use an isolated Python environment, install requirements and run:

```text
python -m unittest discover -s tests -v
python -m compileall -q -x "[.]runtime|[.]git|[.]venv" .
```

The engine and desktop adapters are separated so input/command behavior can be
tested without pressing a real controller or injecting input. Keep new tests
deterministic and mock external apps. Do not interpret CI success as hardware
validation. Follow [manual checks](COMMAND_TESTING.md) for real-device results.

Keep changes focused. Preserve R2 dictation behavior, explicit enable/disable,
neutral rearming, cancellation and release of owned inputs on failure/disconnect/
close. Prefer documented native app APIs and bounded actions over blind clicking.
Speech text must remain data, never executable shell/Python code. Don't log
transcripts, clipboard contents or screenshots by default.

## Source synchronization and assets

The Windows/Mac repositories mirror shared source through scheduled merge/test
workflows. Conflicts stop synchronization. Submit changes to one repository;
maintainers can reconcile both histories. A source update does not replace a
running app or update another person's local edits automatically.

Do not commit local configuration, credentials, logs, native runtimes, environments
or cached product photos. The original source/illustrations are MIT; optional
third-party artwork retains separate rights ([ARTWORK.md](ARTWORK.md)). Documentation
images should use the built-in illustration and harmless simulated/default data.

## Sharing on Reddit

The author plans to gather Reddit feedback to improve the project. There is a
[draft post](docs/REDDIT_POST.md), but no automatic posting. Be explicit about
Mac beta status and the known Surfshark connection issue. Link the manual so
people can check each button and the supported vocabulary before trying it.
