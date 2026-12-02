"""RoSense desktop GUI, no tray or background service."""
from rosense.paths import PROJECT_ROOT

import ctypes
import sys
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import messagebox
from rosense.ui.dashboard import build_interface, refresh_interface
from rosense.core.engine import Engine
from rosense.controller.sdl import SDL
from rosense.platform.windows.apps import Applications, load_settings
from rosense.services.chat_cancel import ChatCancel
from rosense.dictation.settings import load_preferences, PROVIDERS
from rosense.services.diagnostics import log, state, configure as configure_diagnostics
from rosense.commands.mode import CommandMode
if sys.platform == 'darwin':
    from rosense.platform.macos.input import MacInput as DesktopInput
    from rosense.platform.macos.apps import MacApplications as DesktopApplications
else:
    from rosense.platform.windows.input import WindowsInput as DesktopInput
    DesktopApplications = Applications

class App:
    def __init__(self,root):
        self.root = root
        root.title('RoSense Beta | macOS' if sys.platform == 'darwin' else 'RoSense | DualSense productivity')
        output = DesktopInput()
        self.output = output
        self.access_blocked = False
        self.access_mode = 'macOS · BETA'
        if sys.platform == 'win32':
            from rosense.platform.windows.access import is_elevated
            self.access_mode = 'Windows · ' + ('Administrator' if is_elevated() else 'Standard')
        settings = load_settings()
        self.applications = DesktopApplications(settings)
        self.chat_cancel = ChatCancel(self.applications)
        self.engine=Engine(output, output.modifiers_clear, self.applications.activate,
                           getattr(output, 'start_screenshot', None),
                           self.applications.capture_window,
                           lambda action, target: self.applications.control_window(
                               action, target, self.engine.shortcut_pulse),
                           self.chat_cancel.request,
                           getattr(output, 'watch_screenshot', lambda: None));self.sdl=None;self.enabled=False;self.closed=False;self.tick_id=None
        self.commands = CommandMode(self.engine, self.applications)
        self.engine.command_action = self.commands.request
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
        self.status=tk.StringVar(value='Productivity mode is off. Controller access is closed.');self.diagnostics=tk.StringVar(value='Exit before gaming. Closing RoSense stops all remapping.')
        mac = sys.platform == 'darwin'
        default_shortcut = 'CTRL+ALT' if mac else 'CTRL+WIN'
        self.dictation_preferences = load_preferences()
        profile = self.dictation_preferences['profiles'][self.dictation_preferences['provider']]
        self.provider_name = tk.StringVar(value=PROVIDERS[self.dictation_preferences['provider']])
        self.dictation_title = tk.StringVar()
        self.dictation_hint = tk.StringVar()
        self.shortcut=tk.StringVar(value=profile['shortcut']);self.threshold=tk.DoubleVar(value=self.dictation_preferences['r2_activation']);self.gain=tk.DoubleVar(value=1600);self.scroll=tk.DoubleVar(value=16);self.tap=tk.BooleanVar(value=True)
        self.engine.shortcut = tuple(default_shortcut.split('+'))
        if mac:
            self.engine.edit_modifier = 'CMD'
            self.engine.switch_shortcut = ('CMD', 'TAB')
            self.engine.snip_shortcut = ('CTRL', 'CMD', 'SHIFT', '4')
        self.natural_scroll = tk.BooleanVar(value=True)
        self.pinch = tk.BooleanVar(value=True)
        self.pinch_sensitivity = tk.DoubleVar(value=100)
        if mac:
            self.engine.zoom_shortcuts = (('CMD','SHIFT','='), ('CMD','-'))
        build_interface(self)
        refresh_interface(self, force=True)
    def switch(self):
        if self.enabled:self.disable();return
        try:
            self.engine.cleanup()
            self.dictation_view.apply()
            if sys.platform == 'darwin':
                self.output.check_access()
            self.sdl=SDL();self.enabled=True;self.dictation_view.set_locked(True);self.toggle.config(text='Disable productivity mode');self.tick()
        except Exception as e:
            log.exception('Could not enable productivity mode')
            self.disable();messagebox.showerror('RoSense',str(e))
    def tick(self):
        self.tick_id=None
        if not self.enabled:return
        try:
            self.chat_cancel.poll()
            self.engine.threshold=self.threshold.get()/100;self.engine.release_threshold=max(.10,self.engine.threshold-.25);self.engine.pointer_gain=self.gain.get();self.engine.scroll_gain=self.scroll.get();self.engine.tap_enabled=self.tap.get()
            self.engine.natural_scroll = self.natural_scroll.get()
            self.engine.pinch_enabled = self.pinch.get()
            self.engine.pinch_step = .04 * 100 / self.pinch_sensitivity.get()
            previous = state(self.engine, self.sdl.pad is not None)
            frame=self.sdl.poll();self.status.set(self.sdl.status())
            self.diagnostics.set(self.process_frame(frame, time.monotonic()))
            commands = getattr(self, 'commands', None)
            if commands is not None and frame is not None and not self.access_blocked:
                commands.poll()
                if commands.notice:
                    self.diagnostics.set(commands.notice)
            current = state(self.engine, frame is not None)
            if current != previous:
                log.info('Input state (connected, armed, mode, key count, mouse, owner, blocked): %s -> %s',
                         previous, current)
            refresh_interface(self, frame)
            self.tick_id=self.root.after(8,self.tick)
        except Exception as e:
            if isinstance(e, OSError) and not self.input_allowed():
                # Focus can cross the boundary after the guard but before SendInput.
                log.warning('Input permission changed during a poll; paused for recovery')
                self.diagnostics.set('Controller paused over a protected window. Return to another window, or use administrator launch.')
                self.tick_id = self.root.after(8, self.tick)
                return
            log.exception('Input stopped; state=%s', state(self.engine, self.sdl is not None))
            self.disable();messagebox.showerror('Input stopped',str(e))

    def process_frame(self, frame, now):
        # Check permissions even on disconnect, so rejected releases can be retried
        # when focus returns without requiring the controller to reconnect first.
        if not self.input_allowed():
            return ('Input paused over a protected window. Use administrator launch '
                    'for Task Manager; return to another window to resume.')
        if frame is None:
            commands = getattr(self, 'commands', None)
            if commands is not None and (commands.peer or commands.listener):
                commands.close()
            if self.engine.armed or self.engine.held_keys or self.engine.held_mouse:
                self.engine.cleanup()
            return 'Pair the controller over Bluetooth. Release all controls on reconnect.'
        self.engine.step(frame, now)
        return (getattr(getattr(self, 'commands', None), 'notice', '') or
                self.engine.notice or self.applications.notice or
                'Exit before gaming. Closing RoSense stops all remapping.')

    def show_commands(self):
        if not self.enabled or not self.sdl or self.sdl.pad is None:
            messagebox.showinfo('Desktop commands', 'Enable productivity mode and connect your controller first.')
            return
        self.commands.show()

    def input_allowed(self):
        """Pause at an integrity boundary, retaining failed releases for retry."""
        check = getattr(self.output, 'foreground_allowed', lambda: True)
        if not check():
            if not self.access_blocked:
                log.warning('Input paused at a protected foreground window')
            self.access_blocked = True
            try:
                self.engine.cleanup()
            except OSError:
                # UIPI may also reject key-up. Ownership survives until normal focus returns.
                pass
            return False
        if self.access_blocked:
            self.engine.cleanup()
            self.access_blocked = False
            log.info('Input permission restored; waiting for neutral controller')
        return True

    def stop(self):
        log.info('Stopping input; state=%s', state(self.engine, self.sdl is not None))
        self.enabled = False
        tick_id, self.tick_id = self.tick_id, None
        backend, self.sdl = self.sdl, None
        errors = []
        commands = getattr(self, 'commands', None)
        if commands is not None:
            try:
                commands.close()
            except Exception as error:
                errors.append(f'Could not close command helper: {error}')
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
                        log.exception('Input release failed after three attempts')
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
        self.toggle.config(text='Enable productivity mode')
        self.dictation_view.set_locked(False)
        self.status.set('Productivity mode is off. Controller access is closed.')
        self.diagnostics.set('Exit before gaming. Closing RoSense stops all remapping.')
        refresh_interface(self, force=True)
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
    configure_diagnostics()
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        raise SystemExit('RoSense requires 64-bit Python.')
    if sys.platform == 'darwin':
        import fcntl
        from pathlib import Path
        with (PROJECT_ROOT / '.instance.lock').open('a') as lock:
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
        from rosense.platform.windows.access import is_elevated, request_administrator
        if '--standard' not in sys.argv and not is_elevated():
            # Release the instance mutex before the child can try to acquire it.
            kernel.CloseHandle(mutex)
            mutex = None
            try:
                request_administrator()
            except OSError as error:
                raise SystemExit(str(error)) from error
            return
        run_window()
    finally:
        if mutex:
            kernel.CloseHandle(mutex)


def run_window():
    if sys.platform == 'win32':
        identify = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        identify.argtypes = [ctypes.c_wchar_p]
        identify.restype = ctypes.c_long
        identify('RoSense.Desktop')
    root = tk.Tk()
    app = App(root)
    try:
        root.mainloop()
    finally:
        for error in app.stop():
            print(error, file=sys.stderr)


if __name__=='__main__':
    main()
