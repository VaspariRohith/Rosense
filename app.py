"""RoSense: Windows desktop GUI, no tray or background service."""
import ctypes
import sys
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk,messagebox
from engine import Engine
from sdl_backend import SDL
from shortcuts import Applications, load_settings
from chat_cancel import ChatCancel
if sys.platform == 'darwin':
    from mac_input import MacInput as DesktopInput
    from mac_shortcuts import MacApplications as DesktopApplications
else:
    from windows_input import WindowsInput as DesktopInput
    DesktopApplications = Applications

class App:
    def __init__(self,root):
        self.root = root
        root.title('RoSense | DualSense productivity')
        output = DesktopInput()
        self.output = output
        settings = load_settings()
        self.applications = DesktopApplications(settings)
        self.chat_cancel = ChatCancel(self.applications)
        self.engine=Engine(output, output.modifiers_clear, self.applications.activate,
                           getattr(output, 'start_screenshot', None),
                           self.applications.capture_window,
                           lambda action, target: self.applications.control_window(
                               action, target, self.engine.shortcut_pulse),
                           self.chat_cancel.request);self.sdl=None;self.enabled=False;self.closed=False;self.tick_id=None
        self.engine.window_press_window = settings['window_triple_press_ms'] / 1000
        self.engine.switch_initial_delay = settings['switch_initial_delay_ms'] / 1000
        self.engine.switch_repeat_interval = settings['switch_repeat_interval_ms'] / 1000
        self.engine.snip_open_delay = settings['snip_open_delay_ms'] / 1000
        self.engine.right_deadzone = settings['right_stick_deadzone']
        self.engine.right_speed = settings['right_stick_speed']
        self.engine.right_acceleration = settings['right_stick_acceleration']
        self.engine.application_targets = {
            name for name, target in settings['applications'].items() if target.get('target')
        }
        self.status=tk.StringVar(value='Disabled — controller unopened');self.diagnostics=tk.StringVar(value='No active input')
        mac = sys.platform == 'darwin'
        default_shortcut = 'CTRL+ALT' if mac else 'CTRL+WIN'
        self.shortcut=tk.StringVar(value=default_shortcut);self.threshold=tk.DoubleVar(value=65);self.gain=tk.DoubleVar(value=1600);self.scroll=tk.DoubleVar(value=16);self.tap=tk.BooleanVar(value=True)
        self.engine.shortcut = tuple(default_shortcut.split('+'))
        if mac:
            self.engine.edit_modifier = 'CMD'
            self.engine.switch_shortcut = ('CMD', 'TAB')
            self.engine.snip_shortcut = ('CTRL', 'CMD', 'SHIFT', '4')
        self.natural_scroll = tk.BooleanVar(value=True)
        f=ttk.Frame(root,padding=20);f.pack(fill='both',expand=True)
        ttk.Label(f,text='RoSense',font=('Segoe UI',23,'bold')).pack(anchor='w')
        ttk.Label(f,text=f'Wireless DualSense for {"macOS" if mac else "Windows"} • integration prototype').pack(anchor='w',pady=(0,12))
        ttk.Label(f,textvariable=self.status,wraplength=490).pack(anchor='w')
        ttk.Label(f,textvariable=self.diagnostics,wraplength=490).pack(anchor='w',pady=(4,12))
        self.toggle=ttk.Button(f,text='Enable productivity mode',command=self.switch);self.toggle.pack(fill='x',pady=(0,12))
        controls = 'L1: ChatGPT | R1: Claude | R2: Wispr Flow\nHold L2: cycle apps | Release L2: select\nCross: Enter | Circle: Backspace | Square: Copy | Triangle: Paste\nL3: cancel / stop ChatGPT response | R3: screenshot\nR3 in screenshot: start region, then finish region\nLeft stick: scroll | Right stick: pointer\nD-pad up: browser | down: Outlook | left: Explorer\nTouchpad: pointer, tap/click, drag, two-finger scroll'
        if mac:
            controls = controls.replace('Alt+Tab', 'Cmd+Tab').replace('Explorer', 'Finder')
        controls += '\nD-pad right: minimize | 3 quick presses: close app'
        ttk.Label(f,text=controls).pack(anchor='w',pady=(0,12))
        ttk.Label(f,text='Push-to-talk shortcut (match your Wispr Flow settings)').pack(anchor='w')
        shortcuts = ['CTRL+ALT','CTRL+SHIFT','ALT+SHIFT','FN'] if mac else ['CTRL+WIN','CTRL+ALT','CTRL+SHIFT','ALT+SHIFT']
        self.combo=ttk.Combobox(f,textvariable=self.shortcut,values=shortcuts,state='readonly');self.combo.pack(fill='x')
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
            if sys.platform == 'darwin':
                self.output.check_access()
            self.sdl=SDL();self.engine.shortcut=tuple(self.shortcut.get().split('+'));self.enabled=True;self.combo.config(state='disabled');self.toggle.config(text='Disable productivity mode');self.tick()
        except Exception as e:
            self.disable();messagebox.showerror('RoSense',str(e))
    def tick(self):
        self.tick_id=None
        if not self.enabled:return
        try:
            self.chat_cancel.poll()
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
                self.diagnostics.set(f'{readiness} | {self.engine.mode} | R2 {frame.r2:.0%} | fingers {len(frame.fingers)}\n{self.applications.notice}')
            self.tick_id=self.root.after(8,self.tick)
        except Exception as e:
            self.disable();messagebox.showerror('Input stopped',str(e))

    def stop(self):
        self.enabled = False
        tick_id, self.tick_id = self.tick_id, None
        backend, self.sdl = self.sdl, None
        errors = []
        chat_cancel = getattr(self, 'chat_cancel', None)
        if chat_cancel is not None:
            try:
                chat_cancel.close()
            except Exception as error:
                errors.append(f'Could not close chat cancellation helper: {error}')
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
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        raise SystemExit('RoSense requires 64-bit Python.')
    if sys.platform == 'darwin':
        import fcntl
        from pathlib import Path
        with Path(__file__).with_name('.instance.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit('RoSense is already running.')
            run_window()
        return
    if sys.platform != 'win32':
        raise SystemExit('RoSense supports Windows and macOS.')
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
        run_window()
    finally:
        kernel.CloseHandle(mutex)


def run_window():
    root = tk.Tk()
    app = App(root)
    try:
        root.mainloop()
    finally:
        for error in app.stop():
            print(error, file=sys.stderr)


if __name__=='__main__':
    main()
