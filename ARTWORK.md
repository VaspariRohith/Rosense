# Controller artwork

The window uses optional front-view DualSense product images fetched directly
from Sony's PlayStation media CDN during setup. They are stored in `.artwork/`,
excluded from Git and source archives, and are not covered by this project's
MIT license. Copyright and trademarks remain with Sony Interactive Entertainment.
RoSense is an independent project.

Sources retrieved December 1, 2026

- [Chroma Pearl](https://www.playstation.com/en-gb/accessories/dualsense-wireless-controller/buy-now/product/chroma-pearl/)
- [Classic White](https://www.playstation.com/en-gb/accessories/dualsense-wireless-controller/buy-now/)
- [Midnight Black](https://www.playstation.com/en-gb/accessories/dualsense-wireless-controller/buy-now/product/midnight-black/)

The exact CDN URLs and SHA-256 digests are recorded in `controller_art.py`.
If downloading fails or an image changes, setup keeps the built-in illustration.
Run `python controller_art.py` to retry. The application does not fetch images
during startup, controller polling, or finish selection. Cached photographs
work offline. Pillow supplies high-quality resizing. The built-in canvas
illustration and original icon also work without Pillow or downloaded images.

`tools/build_icon.py` generates the original fallback controller mark using
only the Python standard library. Those original PNG/ICO assets are in `assets/`.
When product photos are cached, the application derives its local window icon
from the selected photo. That derived icon is also excluded from Git.

The finish selector is manual and saved in `.appearance.json` per installation.
It does not identify physical shell colors, distinguish two controllers, or
read the current lightbar RGB value. In the pinned SDL 3.4.20 PS5 backend,
RGB values are output effects rather than fields exposed to this application
in an input snapshot. See the [SDL PS5 driver](https://github.com/libsdl-org/SDL/blob/release-3.4.20/src/joystick/hidapi/SDL_hidapi_ps5.c)
and [LED setter](https://wiki.libsdl.org/SDL3/SDL_SetGamepadLED).
RoSense does not set hardware LED colors as part of choosing an appearance.
