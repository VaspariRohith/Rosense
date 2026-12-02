"""Mapper-side command lifecycle. Tick is nonblocking; input ownership stays in Engine."""
from pathlib import Path
from rosense.paths import PROJECT_ROOT, WINDOWS_SCRIPTS
import secrets
import socket
import subprocess
import sys
from time import monotonic

from rosense.commands.protocol import Peer
from rosense.commands.parser import CommandError, parse
from rosense.dictation.settings import parse_shortcut


class CommandMode:
    def __init__(self, engine, applications):
        self.engine, self.applications = engine, applications
        self.listener = self.peer = self.launcher = None
        self.shell_launcher = False
        self.authenticated = False
        self.token = ''
        self.pid = None
        self.serial = 0
        self.session = None
        self.phase = 'idle'
        self.notice = ''
        self.pending = None
        self.keys = ()
        self.deadline = None
        self.cooldown = 0

    def launch(self):
        if self.listener or self.peer:
            return
        listener = socket.socket()
        listener.bind(('127.0.0.1', 0))
        listener.listen(2)
        listener.setblocking(False)
        self.listener = listener
        self.token = secrets.token_hex(32)
        self.deadline = monotonic()+15
        directory = PROJECT_ROOT
        python = Path(sys.executable)
        if sys.platform == 'win32' and python.with_name('pythonw.exe').exists():
            python = python.with_name('pythonw.exe')
        arguments = ['-m', 'rosense.commands.helper', '--port', str(listener.getsockname()[1]),
                     '--token', self.token]
        if sys.platform == 'win32':
            from rosense.platform.windows.access import is_elevated
            if is_elevated():
                self.shell_launcher = True
                self.launcher = subprocess.Popen(['powershell.exe', '-NoProfile', '-NonInteractive',
                    '-ExecutionPolicy', 'Bypass', '-File', str(WINDOWS_SCRIPTS / 'Launch-CommandHelper.ps1'),
                    '-Python', str(python), '-ProjectRoot', str(directory), '-Port', arguments[3],
                    '-Token', self.token], creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
        self.shell_launcher = False
        self.launcher = subprocess.Popen([str(python), *arguments], cwd=directory,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def show(self):
        if self.session is not None:
            self.notice = 'Finish or cancel the current command first.'
            return
        self.launch()
        self.pending = {'action': 'show', 'origin': self.applications.capture_window()}
        self.phase = 'panel'
        self.deadline = monotonic()+15

    def request(self, action):
        now = monotonic()
        if action == 'cancel':
            self.cancel()
        elif action == 'start':
            if now < self.cooldown:
                self.engine.mode = 'IDLE'
                self.notice = 'Please wait for the previous dictation session to finish before another command.'
                return
            self.launch()
            self.serial += 1
            self.session = self.serial
            self.phase = 'preparing'
            self.notice = 'Opening private command buffer. Wait for the listening signal before speaking.'
            self.pending = {'action': 'begin', 'session': self.session,
                            'origin': self.applications.capture_window()}
            self.deadline = now+15
        elif action == 'finish' and self.phase == 'listening':
            self.release()
            self.phase = 'transcribing'
            self.deadline = now+18
            self.notice = 'Waiting for command transcription. L3 cancels.'
            self.peer.send({'action': 'finish', 'session': self.session})

    def release(self):
        errors = []
        for key in reversed(self.keys):
            if key in self.engine.held_keys:
                try:
                    self.engine.key(key, False)
                except OSError as error:
                    errors.append(error)
        if errors:
            raise errors[0]
        if self.keys:
            self.engine.last_dictation_down = monotonic()
        self.keys = ()

    def cancel(self):
        session = self.session
        self.session = None  # Invalidate before any asynchronous late result.
        self.pending = None
        self.phase = 'idle'
        self.deadline = None
        try:
            self.release()
        finally:
            if self.peer and self.authenticated and session is not None:
                try:
                    self.peer.send({'action': 'cancel', 'session': session})
                except (OSError, ValueError):
                    pass
            if session is not None:
                self.cooldown = monotonic()+15
                self.notice = 'Desktop command cancelled. Late command results will not execute.'
            if self.engine.mode == 'COMMAND':
                self.engine.mode = 'IDLE'
                self.engine.armed = False

    def helper_foreground(self):
        window = self.applications.capture_window()
        return bool(window and (window == self.pid if sys.platform == 'darwin' else window[1] == self.pid))

    def handle(self, message):
        event = message.get('event')
        if not self.authenticated:
            if (event != 'hello' or not secrets.compare_digest(str(message.get('token', '')), self.token)
                    or type(message.get('pid')) is not int or message['pid'] <= 0):
                raise ConnectionError('Invalid command helper handshake')
            self.pid = message['pid']
            self.authenticated = True
            if self.listener:
                self.listener.close()
                self.listener = None
            self.deadline = monotonic()+15 if self.pending else None
            return
        if event == 'typed_requested':
            if self.session is not None or not self.engine.armed or not self.helper_foreground():
                self.notice = 'Enable productivity mode, connect the controller and finish the current command first.'
                return
            text = message.get('command')
            parse(text)
            self.serial += 1
            self.session = self.serial
            self.phase = 'executing'
            self.engine.mode = 'COMMAND'
            self.deadline = monotonic()+35
            self.peer.send({'action': 'run_typed', 'session': self.session, 'command': text})
            return
        if message.get('session') != self.session or self.session is None:
            return
        if event == 'ready' and self.phase == 'preparing':
            if not self.helper_foreground():
                raise CommandError('Command box lost focus before recording; no microphone shortcut was sent.')
            self.keys = parse_shortcut(message.get('shortcut', ''))
            self.phase = 'ready'
            self.deadline = monotonic()+5
        elif event == 'finish_requested':
            self.request('finish')
        elif event == 'executing' and self.phase in ('transcribing', 'executing'):
            self.phase = 'executing'
            self.deadline = monotonic()+45
            self.notice = 'Running desktop command. L3 cancels pending steps.'
        elif event == 'cancel_requested':
            self.cancel()
        elif event == 'done':
            self.release()
            self.session = None
            self.phase = 'idle'
            self.deadline = None
            self.engine.mode = 'IDLE'
            self.engine.armed = False
            self.notice = str(message.get('message', 'Command finished.'))[:350]

    def poll(self):
        try:
            if self.launcher and self.launcher.poll() not in (None, 0) and not self.peer:
                raise CommandError('Could not start the normal-permission command helper. Launch from the Windows desktop and retry.')
            if self.listener and not self.peer:
                try:
                    sock, unused = self.listener.accept()
                    self.peer = Peer(sock)
                except BlockingIOError:
                    pass
            if self.peer:
                for message in self.peer.poll():
                    self.handle(message)
                if self.authenticated and self.pending:
                    if sys.platform == 'win32':
                        import ctypes
                        from ctypes import wintypes as W
                        grant = ctypes.WinDLL('user32').AllowSetForegroundWindow
                        grant.argtypes, grant.restype = [W.DWORD], W.BOOL
                        grant(self.pid)
                    self.peer.send(self.pending)
                    self.pending = None
                    if self.phase == 'panel':
                        self.deadline = None
            now = monotonic()
            if self.phase == 'ready':
                # Do not turn an earlier R2 hold into Wispr's native double-press.
                last = self.engine.last_dictation_down
                if last is None or now-last >= .7:
                    if not self.helper_foreground() or not self.engine.modifiers_clear():
                        raise CommandError('Recording cancelled because command focus or keyboard modifiers changed.')
                    self.engine.last_dictation_down = now
                    for key in self.keys:
                        self.engine.key(key, True)
                    self.phase = 'listening'
                    self.notice = 'Desktop command: listening. Speak, then press L2 once. L3 cancels.'
                    self.deadline = now+32
                    self.peer.send({'action': 'listening', 'session': self.session})
            if self.deadline is not None and now > self.deadline:
                raise CommandError('Command timed out. No further action will run. Check Wispr and try again.')
        except (OSError, ConnectionError, ValueError) as error:
            self.close()
            self.notice = str(error) if isinstance(error, CommandError) else 'Command helper closed. L2 double-tap to retry.'

    def close(self):
        connected = self.peer is not None and self.authenticated
        try:
            self.cancel()
        finally:
            if self.peer:
                self.peer.close()
            if self.listener:
                self.listener.close()
            self.peer = self.listener = None
            self.authenticated = False
            self.pid = None
            if self.launcher and self.launcher.poll() is None:
                if connected and not self.shell_launcher:
                    # Give the directly owned helper time to cancel and release
                    # its action-worker shortcuts after EOF, including on Mac.
                    try:
                        self.launcher.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        self.launcher.terminate()
                        self.launcher.wait(timeout=2)
                else:
                    self.launcher.terminate()
                    self.launcher.wait(timeout=2)
            self.launcher = None
