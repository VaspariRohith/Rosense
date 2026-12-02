# Command recovery and app-focus RCA

Date: 2026-12-02.

## Report and evidence

Command mode sometimes appeared stuck behind a previous command; restarting
RoSense helped. An “Open Notepad” command could also leave an existing Notepad
window in the background. Local state logs show command capture entering and
releasing its keyboard inputs, so this was not a permanently missing L2 mapping.
They did not record the native foreground failure or distinguish cancellation
phases. No voice transcript or personal app inventory was read for this review.

The defects below were reproduced with deterministic lifecycle/foreground tests.
They explain the reported behavior; we did not record the user's exact failing
desktop interaction. Real-controller/provider and target-app retesting is still
needed to confirm the complete workflow on that setup.

## 1. An action cancellation imposed an unrelated voice delay

The mapper used a 15-second cooldown whenever any active command was cancelled.
That delay is intentional for cancelled voice capture: a provider can deliver
late text, which must not be mistaken for the next command. But it also applied
after capture had ended and the command was merely trying to launch/focus an app.
Cancelling that slow action therefore blocked the next command unnecessarily.
The status said to wait without showing when it would be ready; the old message
could remain after its deadline. Restarting cleared this local state.

**Fix:** only possible pending voice input triggers transcription quarantine.
Cancelling an app action or pre-microphone preparation permits a new command.
A necessary voice guard now shows a countdown and clears to an explicit Ready
message. Cancellation remains paired with keyboard release/session invalidation.

## 2. A replacement request could be rejected while a worker was stopping

Cancelling marks the previous action for cancellation, but its worker may still
be returning from a bounded native/discovery call. A new request arriving in that
interval was rejected as “Previous action is still stopping.” The request was
not retained, so users had to guess when to try again.

**Fix:** retain one replacement voice request, invalidate the previous session's
results immediately, and start preparation after the worker exits. The panel
shows the wait. A five-second bound returns an explicit retry message if the
worker has not stopped; no new microphone shortcut is sent in that case. L3
cancels the queued request. An active mapper session cannot be overwritten.

## 3. The foreground handoff happened in the wrong order

Before running an action, the helper withdrew its foreground window. It then
made one unchecked `SetForegroundWindow` request. Windows restricts background
processes from changing foreground focus. If that request failed, the action
waited up to ten seconds without retrying. A cold-launched window that appeared
in the background also received no explicit focus request.

**Fix:** keep the command window visible, with topmost disabled, until the target
takes focus. Reuse the existing matching app window rather than relaunching it;
restore it only if minimized. Explicitly focus newly discovered background
windows too. Focus transfer uses bounded retries and verifies the real foreground
window. It stops if another window takes focus, and sends no follow-up keys to an
unverified target. Mac activation errors now report permission failures clearly.
Normal completion hides the command window later without reclaiming target focus.

Windows can still refuse activation. This fix does not disable OS focus rules,
inject Alt to bypass them, or attach arbitrary input threads. See Microsoft's
[SetForegroundWindow requirements](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)
and [scoped foreground permission](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-allowsetforegroundwindow).

## Verification and limits

- Sixteen new regressions cover cancellation phases, countdown expiry, queued
  replacement/timeout/cancel, stale results, preserved focus eligibility,
  existing/cold app activation, bounded focus denial and user focus changes.
- The original reproduction cases failed before the fix; the complete suite now
  contains 318 passing local tests. No regression test focuses a real desktop app.
- Helper startup/EOF cleanup is smoke-tested with a hidden normal-permission
  helper, no begin/show/action message, no controller and no microphone shortcut.
- Native Windows/macOS CI is checked after publication. Mac remains beta; CI
  does not prove real MacBook foreground/provider behavior.
- Diagnostics now record mapper session phases and reset error categories,
  without command text, tokens, app inventories or private file paths.

## Retest after restarting RoSense

1. Open Notepad, switch to a different app, then use L2 to say “Open Notepad.”
   Expect the existing Notepad window in front, ready for R2 dictation.
2. Repeat with Notepad minimized, then with Notepad fully closed.
3. Start another command after a completed command, without restarting RoSense.
4. Cancel an app action with L3, release controls, then double-tap L2 again.
   A still-stopping worker should show a short wait and then start the new capture.
5. Cancel while actually listening/transcribing. Expect a visible 15-second
   late-text guard, followed by Ready. Wait for it before dictating again.
6. During an app handoff, intentionally select a different app. RoSense should
   stop rather than send follow-up keys into that app.

## Follow-up: repeat-command responsiveness

There was no deliberate cooldown after successful execution. However, completion
disarmed the entire controller and required *every* input to be neutral again.
Resting a finger on the touchpad, holding a stick off-center, or pressing the next
L2 gesture before that neutral frame could therefore block another command.

Completion now enables command-only rearming: a **fresh** L2 double-tap can start
the next capture immediately. Held clicks, buttons, pointer motion and scrolling
remain suppressed until neutral. Startup/reconnect/disable/permission-loss
rearming remains strict. The COMMAND READY status explains this partial state.

| RoSense wait | Before | Now | Purpose |
| --- | --- | --- | --- |
| Unchanged transcript after finish/update | 1.2 s | 0.5 s | Allow the provider's final words to settle; every update restarts it. |
| Verified app foreground stability | 0.7 s | 0.15 s | Confirm the target before follow-up keys, which also check focus themselves. |
| Successful result-card display | 7 s | 0.8 s | Visual feedback only; it was never an execution cooldown. Errors remain for 5 s. |
| After-success command rearming | All controls neutral | Fresh L2 accepted immediately | Avoid making a resting finger block the next command. |

Speech-provider processing, app startup and OS focus restrictions still add their
own latency. The cancelled-voice guard remains 15 seconds, and the brief native
hands-free protection remains: neither is a general after-success cooldown.
Thirteen additional tests cover rapid repeat gestures, held inputs, startup and
disconnect safety, typed requests, transcript stability and result-card reuse.
The complete suite now contains 331 tests.
