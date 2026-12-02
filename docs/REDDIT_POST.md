# Draft Reddit post — review before sharing

**Title:** I built RoSense: use a DualSense as a desktop/dictation remote — looking for Windows and Mac beta feedback

I've been building RoSense to use a PS5 DualSense as a desktop mouse, a dictation
remote and a controller for a few everyday voice commands. I'm sharing the source
to get feedback and improve it, especially across different Macs and controllers.

The main workflow:

- Touchpad/right stick for the pointer, left stick for scrolling, plus taps/clicks
  and two-finger gestures. Pinch uses stepped app zoom, not a Precision Touchpad driver.
- R2 for ordinary dictation through Wispr Flow or another compatible shortcut provider.
- Double-tap L2, say something like "Open Notepad" or "Search for electric cars",
  then press L2 once to finish. This uses transcription and defined Python rules,
  without loading another LLM.
- Create switches apps; L1/R1 open ChatGPT/Claude; face buttons handle Enter,
  Backspace, Copy and Paste. R3 starts region capture; L3 cancels.

**Please note the stage of the project:** Windows is a community preview based
on my own usage. **Mac is early beta: I've only tested it roughly, there are bugs,
and many features need much more testing.** Surfshark connection commands are
experimental: opening/searching works, but connecting to Denver still fails in
my latest test. Don't rely on those VPN controls.

It is source-based Python/Tk software, not a signed installer. You need your own
dictation provider setup. RoSense starts disabled and should be closed before
gaming; OS permissions and controller/game compatibility still matter.

- [Windows/source repository](https://github.com/VaspariRohith/Rosense)
- [Mac beta repository](https://github.com/VaspariRohith/Rosense-Mac)
- [User manual, screenshots, every button and command examples](https://github.com/VaspariRohith/Rosense/blob/main/docs/USER_GUIDE.md)

I'd appreciate feedback on what feels natural, what breaks, which everyday
commands people actually want, and Mac setup/permissions/gesture behavior.
Please include OS version, controller model, Bluetooth/USB and specific steps.
Success reports are helpful too. Please don't share private dictation, documents,
account details or VPN credentials in reports.

This is an independent hobby project, not affiliated with Sony/PlayStation,
Wispr or Surfshark. I'm hoping community feedback will help make it much better.
