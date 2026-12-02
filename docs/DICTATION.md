# Dictation preferences

Open **Preferences → Dictation** while productivity mode is disabled. Choose
**Wispr Flow** or **Custom application**, then select one of two activation
methods. Use the keyboard shortcut configured for that method in your provider.
RoSense forwards keyboard events and does not record or transcribe audio.

| Activation | R2 behavior | Visible hands-free settings |
| --- | --- | --- |
| Press and hold to talk | Holds the primary shortcut down while R2 is held, then releases it in reverse order. | Optional “Enable double-press for hands-free dictation” checkbox. |
| Press to start / stop dictation | Sends the provider's start/stop shortcut once per R2 press. Releasing R2 sends nothing. | Hidden. |

## Hold-to-talk and hands-free

Custom application starts with hands-free **unchecked** and no assumed keyboard
shortcut. Enable the checkbox only when your provider supports compatible
hands-free activation. When checked, select one of two actions.

- **Double-press the primary keyboard shortcut** forwards the two actual R2
  press/release cycles. The provider interprets its native double-press gesture.
- **Use a separate hands-free keyboard shortcut** sends that shortcut once for
  two short R2 presses within 500 ms. This mode waits 250 ms before starting a
  normal R2 hold, so a quick double-press does not inject an unwanted primary
  shortcut first. Release both presses between attempts. Repeating the double
  gesture sends the separate shortcut again, with the provider determining
  whether that starts or stops hands-free dictation.

When unchecked, R2 only performs push-to-talk. A rapid second press within
550 ms of the previous primary key-down is guarded to avoid a native double
press. A held repeat starts once that guard expires. A brief repeat tap is
discarded. A long initial hold does not delay the next hold. This is an input
guard, not a way to change a provider's own shortcut definitions or timing.

## Wispr Flow

The initial Wispr Flow profile preserves the existing behavior. It uses
Ctrl+Win on Windows and Control+Option on Mac, with hold-to-talk and native
double-press hands-free enabled. This route has no added recognition delay.
Select the shortcut that matches your installed Flow settings. A saved Wispr
shortcut and hands-free preference are independent of Custom application.

## Persistence and cleanup

Selections, activation methods, primary shortcuts, hands-free opt-in, hands-free
action, separate shortcut and R2 activation threshold are saved automatically.
Each provider retains its own profile. Inactive hands-free fields are hidden
and ignored during validation and activation, while their saved values remain
available if you return to hold-to-talk.

Local files are `dictation_settings.json` on Windows and
`dictation_settings.macos.json` on Mac. Both are excluded from Git and archives.
Editing is locked while productivity mode is enabled. Disable before changing
the provider, activation method or shortcuts. The existing R2 threshold remains
adjustable and its value is also saved.

Cancel releases owned keyboard inputs before sending Escape and discards
pending gestures. Disconnect, disable, close and handled input errors release
owned inputs and clear pending actions. Reconnection requires neutral controls.
Cleanup does not send an unrequested provider-toggle shortcut. Native toggle
and hands-free recording sessions belong to the provider and may continue
after keyboard release. Stop them in the provider before exiting. Whether
Escape stops or discards dictation depends on the provider.

Common modifier, letter, digit, navigation and function-key shortcuts are
supported. Mac letter/digit keys use ANSI physical key positions. Unsupported
names are rejected before controller mapping starts. Key values are based on
[Microsoft's virtual-key reference](https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes),
[SDL's Darwin table](https://github.com/libsdl-org/SDL/blob/release-3.4.20/src/events/scancodes_darwin.h)
and [Apple's USB-to-ADB table](https://github.com/apple-oss-distributions/IOHIDFamily/blob/main/IOHIDFamily/Cosmo_USB2ADB.c).

Automated input-state tests and hidden-window form checks cover these settings.
Actual provider compatibility, native recording state and MacBook behavior
still need testing with the user's configured application.
