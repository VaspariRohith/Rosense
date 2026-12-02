"""Capture only an isolated RoSense preview HWND; never grab the desktop."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
if sys.platform != 'win32':
    raise SystemExit('Documentation HWND capture is Windows-only; no desktop capture fallback.')
sys.path.insert(0,str(ROOT))
from PIL import ImageGrab
from rosense.app import App
from rosense.commands.helper import CommandWindow
from rosense.dictation.settings import defaults
from rosense.commands.parser import load_preferences
from rosense.ui.guide import button_artwork
from rosense.controller.artwork import load_photo
import rosense.platform.windows.apps as shortcuts

DEST = ROOT/'docs/images'
DEST.mkdir(parents=True,exist_ok=True)
user = C.WinDLL('user32',use_last_error=True)
for name,args,result in (
    ('GetAncestor',[W.HWND,W.UINT],W.HWND),
    ('GetWindowLongPtrW',[W.HWND,C.c_int],C.c_ssize_t),
    ('SetWindowLongPtrW',[W.HWND,C.c_int,C.c_ssize_t],C.c_ssize_t),
    ('SetWindowPos',[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT],W.BOOL),
):
    fn=getattr(user,name); fn.argtypes=args; fn.restype=result


def capture(root,name):
    root.update_idletasks()
    width=max(root.winfo_reqwidth(),root.minsize()[0])
    height=max(root.winfo_reqheight(),root.minsize()[1])
    hwnd=user.GetAncestor(root.winfo_id(),2)
    style=user.GetWindowLongPtrW(hwnd,-20)
    user.SetWindowLongPtrW(hwnd,-20,style|0x08000000|0x80)  # NOACTIVATE + TOOLWINDOW
    root.attributes('-alpha',0.0)  # Invisible preview; no foreground or input capture.
    root.geometry(f'{width}x{height}+100+100')
    root.deiconify()
    # geometry() sizes Tk's client area; do not shrink it again to an outer
    # window size, which clips the footer when the layout grows.
    user.SetWindowPos(hwnd,None,100,100,0,0,0x0010|0x0004|0x0001)
    for _ in range(4): root.update()
    picture=ImageGrab.grab(window=hwnd)  # Mandatory own HWND; no screen fallback.
    if len(picture.getcolors(picture.width*picture.height) or []) < 30:
        raise RuntimeError('Own-window capture did not contain the rendered UI')
    picture.save(DEST/name,optimize=True)
    root.withdraw()
    print(name,picture.size)


with tempfile.TemporaryDirectory() as temp:
    directory=Path(temp)
    with patch.object(shortcuts,'CONFIG',directory/'apps.json'), \
         patch.object(shortcuts,'discover_windows_apps',return_value={}), \
         patch.object(shortcuts.winreg,'OpenKey',side_effect=OSError('Preview uses defaults')):
        settings=shortcuts.load_settings()
    if load_photo('Chroma Pearl') is None:
        raise SystemExit('Chroma Pearl artwork is required for the current dashboard capture. Run artwork setup first.')
    root=tk.Tk(); root.withdraw(); root.tk.call('tk','scaling',4/3)
    output=Mock(); output.modifiers_clear.return_value=True
    apps=Mock(); apps.notice=''; apps.capture_window.return_value=None
    with patch('rosense.app.DesktopInput',return_value=output), \
         patch('rosense.app.DesktopApplications',return_value=apps), \
         patch('rosense.app.load_settings',return_value=settings), \
         patch('rosense.app.load_preferences',return_value=defaults()), \
         patch('rosense.platform.windows.access.is_elevated',return_value=False), \
         patch('rosense.ui.dashboard.selected_finish',return_value='Chroma Pearl'):
        app=App(root)
    try:
        app.diagnostics.set('Your controller. Your desktop. Ready when you are.')
        assert app.controller_view.photo is not None
        capture(root,'dashboard.png')
        app.shortcut_guide.canvas.yview_moveto(1)
        capture(root,'controls.png')
        app.shortcut_guide.canvas.yview_moveto(0)
        def descendants(widget):
            yield widget
            for child in widget.winfo_children(): yield from descendants(child)
        notebook=next(widget for widget in descendants(root) if isinstance(widget,ttk.Notebook))
        notebook.select(1)
        capture(root,'preferences.png')
        notebook.select(2)
        capture(root,'commands-tab.png')
        assert app.sdl is None and not app.enabled and output.call_count==0
    finally: app.close()

    root=tk.Tk(); root.withdraw(); root.tk.call('tk','scaling',4/3)
    peer=Mock(); peer.poll.return_value=[]
    desktop=Mock()
    with patch('rosense.commands.helper.DesktopActions',return_value=desktop), \
         patch('rosense.commands.helper.load_preferences',return_value=load_preferences(directory/'commands.json')):
        panel=CommandWindow(root,peer)
    try:
        panel.capture.phase='preview'
        panel.status.set('Typed preview · nothing executes until you choose Run typed command')
        panel.text.insert('1.0','Open a new tab in Notepad')
        panel.finish_button.configure(state='disabled')
        capture(root,'commands.png')
        desktop.execute.assert_not_called()
        desktop.input.assert_not_called()
    finally: panel.close()

for button in ('cross','circle','square','triangle','dpad_up','dpad_down','dpad_left','dpad_right'):
    button_artwork(button,32).save(DEST/(button+'.png'))
print('Documentation images contain only the isolated RoSense preview; no input/recording/controller used.')
