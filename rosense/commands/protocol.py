"""Bounded JSON transport. No pickle, shell execution or transcript logging."""
import json
import socket

MAX_MESSAGE = 16_384
TRANSCRIPT_SETTLE_SECONDS = .5


class Peer:
    def __init__(self, sock):
        self.sock = sock
        sock.setblocking(False)
        self.buffer = b''
        self.outgoing = b''

    def send(self, message):
        data = json.dumps(message, ensure_ascii=True).encode('ascii')+b'\n'
        if len(data) > MAX_MESSAGE or len(self.outgoing)+len(data) > MAX_MESSAGE*4:
            raise ValueError('Command message exceeds limit')
        self.outgoing += data
        self.flush()

    def flush(self):
        if self.outgoing:
            try:
                count = self.sock.send(self.outgoing)
                if count == 0:
                    raise ConnectionError('Command helper disconnected')
                self.outgoing = self.outgoing[count:]
            except BlockingIOError:
                pass

    def poll(self):
        self.flush()
        try:
            data = self.sock.recv(MAX_MESSAGE)
            if not data:
                raise ConnectionError('Command helper disconnected')
            self.buffer += data
        except BlockingIOError:
            pass
        if len(self.buffer) > MAX_MESSAGE*2:
            raise ValueError('Command helper message exceeds limit')
        messages = []
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            if len(line) > MAX_MESSAGE:
                raise ValueError('Command helper message exceeds limit')
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError('Invalid command helper message')
            messages.append(message)
        return messages

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


class Capture:
    """Ignore late results and wait for a stable post-release transcript."""
    def __init__(self):
        self.session = None
        self.phase = 'idle'
        self.text = ''
        self.changed_at = self.started_at = 0
        self.finished_at = None

    def begin(self, session, now):
        self.session = session
        self.phase = 'preparing'
        self.text = ''
        self.changed_at = self.started_at = now
        self.finished_at = None

    def finish(self, now):
        if self.phase == 'listening':
            self.phase = 'transcribing'
            self.finished_at = now
            self.changed_at = now

    def update(self, text, now):
        if self.phase in ('listening', 'transcribing') and text != self.text:
            self.text = text
            self.changed_at = now

    def ready(self, now):
        return (self.phase == 'transcribing' and bool(self.text.strip()) and
                now-self.finished_at >= .2 and now-self.changed_at >= TRANSCRIPT_SETTLE_SECONDS)

    def expired(self, now):
        return ((self.phase in ('preparing', 'listening') and now-self.started_at > 30)
                or (self.phase == 'transcribing' and now-self.finished_at > 15))

    def cancel(self):
        self.session = None
        self.phase = 'idle'
        self.text = ''
