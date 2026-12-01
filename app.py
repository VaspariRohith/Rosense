"""RoSense: Windows desktop GUI, no tray or background service."""
import ctypes
import sys
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk,messagebox
from engine import Engine
from sdl_backend import SDL
from windows_input import WindowsInput

class App:
    def __init__(self,root):
        self.root = root
        root.title('RoSense | DualSense productivity')
        output = WindowsInput()
        self.engine=Engine(output, output.modifiers_clear);self.sdl=None;self.enabled=False;self.closed=False;self.tick_id=None
        self.status=tk.StringVar(value='Disabled — controller unopened');self.diagnostics=tk.StringVar(value='No active input')
        self.shortcut=tk.StringVar(value='CTRL+WIN');self.threshold=tk.DoubleVar(value=65);self.gain=tk.DoubleVar(value=1600);self.scroll=tk.DoubleVar(value=16);self.tap=tk.BooleanVar(value=True)
        self.natural_scroll = tk.BooleanVar(value=True)
        f=ttk.Frame(root,padding=20);f.pack(fill='both',expand=True)
        ttk.Label(f,text='RoSense',font=('Segoe UI',23,'bold')).pack(anchor='w')
        ttk.Label(f,text='Wireless DualSense for Windows • prototype v0.1').pack(anchor='w',pady=(0,12))
        ttk.Label(f,textvariable=self.status,wraplength=490).pack(anchor='w')
        ttk.Label(f,textvariable=self.diagnostics,wraplength=490).pack(anchor='w',pady=(4,12))
        self.toggle=ttk.Button(f,text='Enable productivity mode',command=self.switch);self.toggle.pack(fill='x',pady=(0,12))
        ttk.Label(f,text='R2 hold / double press: Wispr Flow   |   Cross: Enter\nCircle: Backspace   |   L3 + R3: Escape\nLeft stick up/down: vertical scrolling\nTouchpad: pointer, tap/click, drag, two-finger scroll').pack(anchor='w',pady=(0,12))
        ttk.Label(f,text='Push-to-talk shortcut (match your Wispr Flow settings)').pack(anchor='w')
        self.combo=ttk.Combobox(f,textvariable=self.shortcut,values=['CTRL+WIN','CTRL+ALT','CTRL+SHIFT','ALT+SHIFT'],state='readonly');self.combo.pack(fill='x')
        for label,var,lo,hi in [('R2 activation % (release is 25 points lower)',self.threshold,35,95),('Pointer sensitivity',self.gain,400,3200),('Scroll sensitivity',self.scroll,4,40)]:
            row=ttk.Frame(f);row.pack(fill='x',pady=(7,0));ttk.Label(row,text=label).pack(side='left');value=ttk.Label(row,text=str(round(var.get())));value.pack(side='right');ttk.Scale(f,from_=lo,to=hi,variable=var,command=lambda x,l=value:l.config(text=str(round(float(x))))).pack(fill='x')
        ttk.Checkbutton(f,text='Tap to click',variable=self.tap).pack(anchor='w',pady=8)
        ttk.Checkbutton(f,text='Natural scrolling',variable=self.natural_scroll).pack(anchor='w')
        ttk.Label(f,text='Exit before gaming. If a game cannot see the controller after exit, power-cycle it. No startup service or permanent remapping.',wraplength=485).pack(anchor='w',pady=(4,8))
        ttk.Button(f,text='Exit RoSense',command=self.close).pack(fill='x',side='bottom')
        root.protocol('WM_DELETE_WINDOW',self.close)
        root.update_idletasks()
        width = max(560, root.winfo_reqwidth())
        height = root.winfo_reqheight()
        root.minsize(width, height)
    def switch(self):
        if self.enabled:self.disable();return
        try:
            self.engine.cleanup()
            self.sdl=SDL();self.engine.shortcut=tuple(self.shortcut.get().split('+'));self.enabled=True;self.combo.config(state='disabled');self.toggle.config(text='Disable productivity mode');self.tick()
        except Exception as e:
            self.disable();messagebox.showerror('RoSense',str(e))
    def tick(self):
        self.tick_id=None
        if not self.enabled:return
        try:
            self.engine.threshold=self.threshold.get()/100;self.engine.release_threshold=max(.10,self.engine.threshold-.25);self.engine.pointer_gain=self.gain.get();self.engine.scroll_gain=self.scroll.get();self.engine.tap_enabled=self.tap.get()
            self.engine.natural_scroll = self.natural_scroll.get()
            frame=self.sdl.poll();self.status.set(self.sdl.status())
            if frame is None:
                if self.engine.armed or self.engine.held_keys or self.engine.held_mouse:self.engine.cleanup()
                self.diagnostics.set('Pair the controller over Bluetooth. Release all controls on reconnect.')
            else:
                self.engine.step(frame,time.monotonic())
                readiness = 'Ready' if self.engine.armed else 'Release controls to arm'
                if self.engine.trigger_blocked:
                    readiness = 'Release R2 and keyboard modifiers'
                self.diagnostics.set(f'{readiness} | R2 {frame.r2:.0%} | fingers {len(frame.fingers)} | click {int(frame.click)}')
            self.tick_id=self.root.after(8,self.tick)
        except Exception as e:
            self.disable();messagebox.showerror('Input stopped',str(e))

    def stop(self):
        self.enabled = False
        tick_id, self.tick_id = self.tick_id, None
        backend, self.sdl = self.sdl, None
        errors = []
        try:
            if tick_id is not None:
                self.root.after_cancel(tick_id)
        except tk.TclError as error:
            errors.append(str(error))
        try:
            for attempt in range(3):
                try:
                    self.engine.cleanup()
                    break
                except Exception as error:
                    if attempt == 2:
                        errors.append(f'Could not release an input: {error}')
        finally:
            if backend is not None:
                try:
                    backend.close()
                except Exception as error:
                    errors.append(f'Could not close SDL: {error}')
        return errors

    def disable(self):
        errors = self.stop()
        self.toggle.config(text='Enable productivity mode');self.combo.config(state='readonly');self.status.set('Disabled — controller closed');self.diagnostics.set('No active input')
        if errors:
            messagebox.showwarning('Input cleanup', '\n'.join(errors))

    def close(self):
        if self.closed:return
        self.closed = True
        try:
            for error in self.stop():
                print(error, file=sys.stderr)
        finally:
            self.root.destroy()


def main():
    if sys.platform != 'win32' or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise SystemExit('RoSense requires Windows x64 and 64-bit Python.')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    create_mutex = kernel.CreateMutexW
    create_mutex.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    create_mutex.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    mutex = create_mutex(None, False, r'Local\RoSense.DesktopMapper')
    already_running = ctypes.get_last_error() == 183
    if not mutex:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if already_running:
            raise SystemExit('RoSense is already running in this Windows session.')
        root = tk.Tk()
        app = App(root)
        try:
            root.mainloop()
        finally:
            for error in app.stop():
                print(error, file=sys.stderr)
    finally:
        kernel.CloseHandle(mutex)

if __name__=='__main__':
    main()
