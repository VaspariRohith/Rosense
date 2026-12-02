# Known issues and experimental integrations

## Mac beta

The Mac version has only rough real-device testing. Expect bugs. Accessibility,
app/window focus, TextEdit menus, dictation delivery, screenshot scaling and
Bluetooth behavior need broader testing. Mac Command+Tab cycles apps; triple
D-pad Right requests app quit. [Mac setup and testing](../README-Mac.md).

## Controller and desktop behavior

- Edge's standard controls and artwork are supported; paddles/Fn remain unmapped.
- Pinch sends stepped app zoom shortcuts; it is not native continuous magnification.
- Standard Windows launch pauses over elevated apps; administrator launch is available.
- App dialogs, foreground restrictions and language/version differences can prevent an action.
- External dictation can finish processing after cancellation. Stop hands-free before exit.
- Bluetooth enhanced reports can affect other software until the controller is reconnected.
- There is no signed standalone installer/app bundle yet.

## Experimental VPN integration

Surfshark automation is under development on Windows and unsupported on Mac.
The latest city test reached the Denver search result but did not connect.
Quick-connect/disconnect are also unverified. Connect and verify VPN state in
its own app; do not rely on RoSense for a connection.

Recognized experimental phrases include “Connect to Denver,” “Connect Surfshark,”
and “Disconnect Surfshark.” See the [technical command guide](COMMAND_TESTING.md)
when testing. These are experiments, separate from the recommended first-run flow.
