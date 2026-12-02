"""Normal-permission Wispr transcript window and bounded desktop action worker."""
from rosense.paths import ASSETS

import argparse
import os
from pathlib import Path
import queue
import socket
import sys
import threading
from time import monotonic
from math import ceil
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog

from rosense.commands.actions import DesktopActions
from rosense.commands.protocol import Capture, Peer
from rosense.commands.parser import CommandError, describe, load_preferences, normal, parse, save_preferences


class CommandWindow:
    def __init__(self, root, peer):
        self.root, self.peer = root, peer
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', background='#101820', foreground='#edf3f5', font=('Segoe UI', 10))
        style.configure('TButton', background='#30434f', foreground='#edf3f5', padding=(10, 8))
        style.map('TButton', background=[('active', '#435765')])
        style.configure('TEntry', fieldbackground='#19252f', foreground='#edf3f5')
        self.capture = Capture()
        self.preferences = load_preferences()
        self.desktop = DesktopActions(self.preferences)
        self.results = queue.Queue()
        self.worker = None
        self.pending_begin = None
        self.worker_deadline = None
        self.catalogue_worker = None
        self.origin = None
        self.closed = False
        self.hidden_at = None
        self.focus_deadline = None
        self.focus_candidate_at = None
        self.quarantine_until = None
        self.provider_window = None
        self.provider_cached = False
        root.title('RoSense · Desktop command')
        root.configure(bg='#101820')
        root.geometry('650x440')
        root.minsize(650, 420)
        self.icon = tk.PhotoImage(master=root, file=str(ASSETS / 'controller-32.png'))
        root.iconphoto(True, self.icon)
        frame = ttk.Frame(root, padding=22)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Desktop command', font=('Segoe UI', 19, 'bold')).pack(anchor='w')
        style.configure('Beta.TLabel', foreground='#f2c879' if sys.platform == 'darwin' else '#9caebc')
        ttk.Label(frame, text=('Mac beta · double-tap L2 to speak a desktop command.'
                  if sys.platform == 'darwin' else
                  'L2 twice: start · L2 once: finish · L3: cancel · R2: ordinary dictation'),
                  style='Beta.TLabel', wraplength=580).pack(anchor='w', pady=(8, 0))
        self.status = tk.StringVar(value='Ready')
        ttk.Label(frame, textvariable=self.status, wraplength=580).pack(anchor='w', pady=(8, 10))
        self.text = tk.Text(frame, height=4, width=48, wrap='word', font=('Segoe UI', 14),
                            bg='#19252f', fg='#edf3f5', insertbackground='#79e4c1',
                            undo=False, relief='flat', padx=12, pady=12)
        self.text.pack(fill='both', expand=True)
        ttk.Label(frame, text='L2: stop speaking and run · L3 / Escape: cancel\n'
                  'Try: “Open Notepad”, “Search for weather”, “Open Edge and go to history”.',
                  wraplength=580).pack(anchor='w', pady=12)
        buttons = ttk.Frame(frame)
        buttons.pack(fill='x')
        self.finish_button = ttk.Button(buttons, text='Finish speaking', command=self.request_finish)
        self.finish_button.pack(side='left')
        self.run_button = ttk.Button(buttons, text='Preview typed command', command=self.preview)
        self.run_button.pack(side='left', padx=8)
        ttk.Button(buttons, text='Cancel', command=self.request_cancel).pack(side='left')
        self.settings_button = ttk.Button(buttons, text='Settings', command=self.settings)
        self.settings_button.pack(side='right')
        root.protocol('WM_DELETE_WINDOW', self.request_cancel)
        root.bind('<Escape>', lambda event: self.request_cancel())
        # Keep command text in this private widget while Wispr is processing.
        # Keyboard input still works in the typed test panel; Return never submits.
        root.withdraw()
        root.after(20, self.tick)

    def send(self, event, **extra):
        self.peer.send({'event': event, 'session': self.capture.session, **extra})

    def show(self):
        self.hidden_at = None
        self.root.deiconify()
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.text.focus_force()
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes as W
            user = ctypes.WinDLL('user32')
            user.GetAncestor.argtypes, user.GetAncestor.restype = [W.HWND, W.UINT], W.HWND
            user.SetForegroundWindow.argtypes, user.SetForegroundWindow.restype = [W.HWND], W.BOOL
            user.SetForegroundWindow(user.GetAncestor(self.root.winfo_id(), 2))

    def focused(self):
        if self.root.focus_get() != self.text:
            return False
        if sys.platform == 'win32':
            from ctypes import wintypes as W
            import ctypes
            window = self.desktop.windows.capture_window()
            if not window:
                return False
            user = self.desktop.windows.user32
            user.GetAncestor.argtypes, user.GetAncestor.restype = [W.HWND, W.UINT], W.HWND
            return (window[1] == os.getpid() and
                    window[0] == user.GetAncestor(self.root.winfo_id(), 2))
        return self.desktop.windows.capture_window() == os.getpid()

    def begin(self, message):
        if self.quarantine_until and monotonic() < self.quarantine_until:
            remaining = ceil(self.quarantine_until-monotonic())
            self.peer.send({'event': 'done', 'session': message['session'],
                            'message': f'Clearing cancelled voice input ({remaining}s). Wait before dictating.',
                            'retry_after': remaining})
            return
        self.cancel(notify=False)
        settings_window = getattr(self, 'settings_window', None)
        if settings_window is not None and settings_window.winfo_exists():
            settings_window.destroy()
        if self.worker and self.worker.is_alive():
            # Invalidate old results immediately; keep this new request until its
            # cancelled predecessor exits instead of silently dropping it.
            self.capture.begin(message['session'], monotonic())
            self.capture.phase = 'waiting_worker'
            self.pending_begin = dict(message)
            self.worker_deadline = monotonic()+5
            self.status.set('Stopping the previous action (5s maximum). Your new command will start next.')
            self.run_button.configure(state='disabled')
            self.finish_button.configure(state='disabled')
            self.settings_button.configure(state='disabled')
            self.show()
            return
        self.capture.begin(message['session'], monotonic())
        self.origin = message.get('origin')
        if isinstance(self.origin, list):
            self.origin = tuple(self.origin)
        self.text.configure(state='normal')
        self.text.delete('1.0', 'end')
        self.settings_button.configure(state='disabled')
        self.run_button.configure(state='disabled')
        self.finish_button.configure(state='disabled')
        self.status.set('Preparing microphone · click the command box if Windows blocks focus.')
        self.show()
        self.focus_deadline = monotonic()+8
        self.focus_candidate_at = None

    def advance_pending(self, now):
        if not getattr(self, 'pending_begin', None):
            return
        if not self.worker or not self.worker.is_alive():
            message = self.pending_begin
            self.pending_begin = None
            self.worker_deadline = None
            self.begin(message)
        elif now >= self.worker_deadline:
            self.pending_begin = None
            self.worker_deadline = None
            self.done('Previous action is still stopping. No new microphone shortcut was sent. Double-tap L2 to retry.',
                      error_category='CommandError')
        else:
            self.status.set(f'Stopping the previous action ({ceil(self.worker_deadline-now)}s maximum). Your new command starts next. L3 cancels.')

    def request_finish(self):
        if self.capture.phase == 'listening':
            self.text.focus_set()
            self.send('finish_requested')

    def request_cancel(self):
        if self.capture.phase == 'quarantine':
            return 'break'
        quarantine = self.capture.phase in ('waiting', 'listening', 'transcribing', 'quarantine')
        self.send('cancel_requested', quarantine=quarantine)
        self.cancel(quarantine=quarantine)
        return 'break'

    def provider_foreground(self):
        window = self.desktop.windows.capture_window()
        if window != self.provider_window:
            self.provider_window = window
            self.provider_cached = bool(window and self.desktop.identity(window) in
                ('wispr flow.exe', 'wispr flow helper.exe', 'wisprflow.exe', 'flow.exe',
                 'wispr flow', 'wispr flow helper', 'wisprflow', 'flow'))
        return self.provider_cached

    def dismiss_provider(self):
        try:
            if (self.focused() or self.provider_foreground()) and self.desktop.input.modifiers_clear():
                try:
                    self.desktop.input('key', 'ESC', True)
                finally:
                    self.desktop.input('key', 'ESC', False)
        except (OSError, CommandError):
            pass

    def cancel(self, notify=False, quarantine=False):
        voice = self.capture.phase in ('preparing', 'waiting', 'listening', 'transcribing', 'quarantine')
        self.desktop.cancelled.set()
        self.pending_begin = None
        self.worker_deadline = None
        self.capture.cancel()
        self.run_button.configure(text='Preview typed command', command=self.preview)
        self.text.configure(state='normal')
        self.text.delete('1.0', 'end')
        if quarantine and voice:
            # Keep the old private text sink alive for delayed provider output.
            # New command sessions cannot consume a cancelled session's text.
            self.capture.phase = 'quarantine'
            self.quarantine_until = monotonic()+15
            self.status.set('Cancelled. Discarding late transcription for 15 seconds. Wait before dictating again.')
            self.root.attributes('-topmost', False)
            self.finish_button.configure(state='disabled')
            self.run_button.configure(state='disabled')
            self.settings_button.configure(state='disabled')
            self.root.after(60, self.dismiss_provider)
        else:
            self.root.withdraw()
            self.quarantine_until = None
        self.hidden_at = self.focus_deadline = None
        if notify:
            self.send('cancel_requested')

    def finish(self):
        if self.capture.phase != 'listening':
            return
        self.capture.finish(monotonic())
        self.finish_button.configure(state='disabled')
        self.status.set('Waiting for Wispr transcription · L3 cancels. Stay in this command window.')

    def done(self, message, error_category=None):
        self.capture.phase = 'done'
        self.send('done', message=message, error_category=error_category)
        self.status.set(message+'\nDouble-tap L2 for another command; use R2 for text in the target app.')
        self.root.attributes('-topmost', False)
        self.text.configure(state='normal')
        self.settings_button.configure(state='normal')
        self.run_button.configure(state='normal')
        self.hidden_at = monotonic()+(5 if error_category else .8)

    def execute(self, command):
        if self.worker and self.worker.is_alive():
            self.done('Previous action is still stopping. Try again shortly.')
            return
        self.capture.phase = 'executing'
        self.send('executing')
        self.text.configure(state='disabled')
        self.status.set(describe(command)+'…')
        self.run_button.configure(state='disabled')
        self.settings_button.configure(state='disabled')
        self.root.attributes('-topmost', False)
        # Keep our foreground eligibility until the action transfers focus.
        # Hiding first can make Windows reject SetForegroundWindow. Once the
        # target is selected this normal window stays behind it and hides later.
        session = self.capture.session
        self.desktop.cancelled = threading.Event()
        def work():
            error_category = None
            try:
                result = self.desktop.execute(command, self.origin)
            except CommandError as error:
                result = str(error)
                error_category = 'CommandError'
            except Exception:
                # Do not expose/log transcripts, app inventories, file paths or API errors.
                result = 'The application action failed. Check the target app and try again.'
                error_category = 'UnexpectedActionError'
            self.results.put((session, result, error_category))
        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def preview(self):
        try:
            command = parse(self.text.get('1.0', 'end-1c'))
            # An explicit click is required to run a typed test; preview itself does nothing.
            self.status.set(describe(command)+': '+(command.argument or command.app))
            self.run_button.configure(text='Run typed command', command=lambda: self.execute_typed(command))
        except CommandError as error:
            self.status.set(str(error))

    def execute_typed(self, command):
        self.peer.send({'event': 'typed_requested', 'command': self.text.get('1.0', 'end-1c')})
        self.run_button.configure(text='Preview typed command', command=self.preview)

    def settings(self):
        window = tk.Toplevel(self.root)
        self.settings_window = window
        window.title('RoSense · Command settings')
        window.transient(self.root)
        window.geometry('590x460')
        frame = ttk.Frame(window, padding=20)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Command mode uses a hold-to-talk shortcut.', font=('Segoe UI', 12, 'bold')).pack(anchor='w')
        ttk.Label(frame, text='Wispr Command Mode beta is not needed. This shortcut is independent of R2.\n'
                  'Set it to the normal hold-to-talk shortcut in Wispr (or a compatible provider).',
                  wraplength=510).pack(anchor='w', pady=10)
        shortcut = tk.StringVar(value=self.preferences['shortcut'])
        ttk.Entry(frame, textvariable=shortcut).pack(fill='x')
        ttk.Label(frame, text='Default browser name (blank: detect automatically)').pack(anchor='w', pady=(14, 4))
        browser = tk.StringVar(value=self.preferences['browser'])
        ttk.Entry(frame, textvariable=browser).pack(fill='x')
        feedback = tk.StringVar(value='Aliases are saved locally. Spoken names must match exactly.')
        self.settings_feedback = feedback
        ttk.Label(frame, textvariable=feedback, wraplength=510).pack(anchor='w', pady=12)
        def alias(kind):
            name = simpledialog.askstring('Spoken name', 'Name you will say:', parent=window)
            if not name:
                return
            if kind == 'vpn_locations':
                target = simpledialog.askstring('Surfshark location', 'Exact location name displayed by Surfshark:', parent=window)
            else:
                target = filedialog.askopenfilename(parent=window,
                    title='Select application/shortcut' if kind == 'applications' else 'Select document',
                    filetypes=[('Application or shortcut', '*.exe *.lnk *.app')] if kind == 'applications'
                              else [('Documents', '*.docx *.xlsx *.doc *.xls *.txt *.pdf *.csv *.pptx')])
                if sys.platform == 'darwin' and kind == 'applications' and not target:
                    target = filedialog.askdirectory(parent=window, title='Select the .app bundle')
            if target:
                self.preferences[kind][normal(name)] = target
                save_preferences(self.preferences)
                feedback.set('Alias saved: '+name)
        for label, kind in (('Add application alias', 'applications'), ('Add file alias', 'files'),
                            ('Add Surfshark location alias (experimental)', 'vpn_locations')):
            ttk.Button(frame, text=label, command=lambda kind=kind: alias(kind)).pack(anchor='w', pady=3)
        def refresh_apps():
            if self.catalogue_worker and self.catalogue_worker.is_alive():
                return
            feedback.set('Refreshing installed apps…')
            def refresh():
                try:
                    count = self.desktop.catalogue.refresh()
                    result = f'App catalogue refreshed: {count} entries. Newly installed apps are ready.'
                except Exception:
                    result = 'App discovery failed. Try again or add an application alias.'
                self.results.put(('catalogue', result))
            self.catalogue_worker = threading.Thread(target=refresh, daemon=True)
            self.catalogue_worker.start()
        ttk.Button(frame, text='Refresh apps', command=refresh_apps).pack(anchor='w', pady=3)
        def save():
            from rosense.dictation.settings import parse_shortcut
            try:
                parse_shortcut(shortcut.get())
                self.preferences.update(shortcut=shortcut.get(), browser=browser.get().strip())
                save_preferences(self.preferences)
                window.destroy()
            except (ValueError, OSError) as error:
                feedback.set(str(error))
        ttk.Button(frame, text='Save', command=save).pack(anchor='e')

    def handle(self, message):
        action = message.get('action')
        if action == 'begin':
            self.begin(message)
        elif action == 'show':
            if self.quarantine_until and monotonic() < self.quarantine_until:
                return
            self.cancel()
            self.capture.phase = 'preview'
            self.origin = message.get('origin')
            if isinstance(self.origin, list):
                self.origin = tuple(self.origin)
            self.show()
            self.root.attributes('-topmost', False)
            self.status.set('Type a command and preview it. No microphone or action starts automatically.')
            self.settings_button.configure(state='normal')
            self.run_button.configure(state='normal')
            self.finish_button.configure(state='disabled')
        elif action == 'run_typed':
            self.cancel()
            self.capture.begin(message['session'], monotonic())
            try:
                self.execute(parse(message['command']))
            except CommandError as error:
                self.done(str(error))
        elif message.get('session') == self.capture.session:
            if action == 'listening':
                self.capture.phase = 'listening'
                self.capture.started_at = monotonic()
                self.status.set('Listening · speak your command, then press L2 once. L3 cancels.')
                self.finish_button.configure(state='normal')
                self.root.bell()
            elif action == 'finish':
                self.finish()
            elif action == 'cancel':
                self.cancel(quarantine=message.get('quarantine', True))

    def tick(self):
        if self.closed:
            return
        try:
            for message in self.peer.poll():
                self.handle(message)
            now = monotonic()
            self.advance_pending(now)
            if self.capture.phase == 'preparing':
                if self.focused():
                    self.focus_candidate_at = self.focus_candidate_at or now
                    if now-self.focus_candidate_at > .2:
                        self.send('ready', shortcut=self.preferences['shortcut'])
                        self.focus_deadline = None
                        self.capture.phase = 'waiting'
                else:
                    self.focus_candidate_at = None
                    if self.focus_deadline and now > self.focus_deadline:
                        self.done('Could not focus the command box. Open Commands and click it, then try L2 again.')
            if self.capture.phase in ('listening', 'transcribing'):
                self.capture.update(self.text.get('1.0', 'end-1c'), now)
                # Wispr's own overlay can briefly own foreground while recording.
                # After release, refocus is intentionally not forced onto another app.
                if not self.focused() and not self.provider_foreground():
                    self.request_cancel()
                elif self.capture.ready(now):
                    try:
                        command = parse(self.capture.text)
                    except CommandError as error:
                        self.done(str(error))
                    else:
                        self.execute(command)
                elif self.capture.expired(now):
                    self.request_cancel()
            while not self.results.empty():
                record = self.results.get_nowait()
                session, result = record[:2]
                error_category = record[2] if len(record) > 2 else None
                if session == 'catalogue':
                    self.status.set(result)
                    feedback = getattr(self, 'settings_feedback', None)
                    if feedback is not None:
                        feedback.set(result)
                elif session is not None and session == self.capture.session:
                    # Report through main dashboard without stealing target app focus.
                    self.done(result, error_category=error_category)
            if self.hidden_at and now >= self.hidden_at:
                self.cancel()
            if self.quarantine_until and now >= self.quarantine_until:
                self.cancel()
                self.status.set('Ready. Double-tap L2 to speak a new command.')
            elif self.quarantine_until:
                self.status.set(f'Cancelled voice input · clearing late text ({ceil(self.quarantine_until-now)}s). Wait before dictating again.')
            self.root.after(30, self.tick)
        except (OSError, ConnectionError, ValueError, tk.TclError):
            self.close()

    def close(self):
        self.closed = True
        self.desktop.cancelled.set()
        if self.capture.phase in ('waiting', 'listening', 'transcribing', 'quarantine'):
            self.dismiss_provider()
        if self.worker and self.worker.is_alive():
            self.worker.join(timeout=1)
        release_click = getattr(self.desktop.input, 'release_click', None)
        if release_click is not None:
            for attempt in range(3):
                try:
                    release_click()
                    break
                except OSError:
                    pass
        self.peer.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--token', required=True)
    args = parser.parse_args()
    if sys.platform == 'win32':
        from rosense.platform.windows.access import is_elevated
        if is_elevated():
            raise SystemExit('Command capture must run at normal permissions. Launch RoSense from the Windows desktop.')
    sock = socket.create_connection(('127.0.0.1', args.port), timeout=8)
    peer = Peer(sock)
    peer.send({'event': 'hello', 'token': args.token, 'pid': os.getpid()})
    root = tk.Tk()
    root.withdraw()
    try:
        window = CommandWindow(root, peer)
        root.mainloop()
    finally:
        peer.close()


if __name__ == '__main__':
    main()
