"""MIDI byte stream -> readable messages (for the 6850 MIDI OUT monitor).

Timing clock ($F8) and active sensing ($FE) are counted but not listed.
"""
from collections import deque
from threading import Lock

REALTIME = {0xFA: 'Start', 0xFB: 'Continue', 0xFC: 'Stop', 0xFF: 'Reset'}
SIZES = {0x80: 3, 0x90: 3, 0xA0: 3, 0xB0: 3, 0xC0: 2, 0xD0: 2, 0xE0: 3}
SDS6_CHANNELS = ('Bass', 'Snare', 'Hi Tom', 'Med Tom', 'Low Tom', 'Cymbal', 'Hi-Hat', 'HH Open')


class MidiMonitor:
    def __init__(self, max_lines=500):
        self.lines = deque(maxlen=max_lines)     # decoded messages, newest last
        self.clocks = 0
        self.listeners = []                      # callables(text) for every new message
        self.message_listeners = []              # callables(bytes list) for channel messages
        self._msg = []
        self._sysex = None
        self._lock = Lock()

    def _emit(self, text):
        with self._lock:
            self.lines.append(text)
        for listener in self.listeners:
            listener(text)

    def log(self, text):
        """Add a line that is not a 6850 byte (e.g. a voice hit, --voices)."""
        self._emit(text)

    def take(self):
        """Remove and return the messages decoded since the last call (thread safe)."""
        with self._lock:
            lines = list(self.lines)
            self.lines.clear()
        return lines

    def feed(self, b):
        if b >= 0xF8:                                # real time: may appear anywhere
            if b == 0xF8:
                self.clocks += 1
            elif b in REALTIME:
                self._emit(REALTIME[b])
            return
        if self._sysex is not None:
            if b == 0xF7:
                data = self._sysex
                head = ' '.join(f'{x:02X}' for x in data[:4])
                self._emit(f'SysEx F0 {head}{" ..." if len(data) > 4 else ""} F7  ({len(data) + 2} bytes)')
                self._sysex = None
            elif b < 0x80:
                self._sysex.append(b)
            return
        if b == 0xF0:
            self._sysex = []
            return
        msg = self._msg
        if b & 0x80:
            msg[:] = [b]
        elif msg:
            msg.append(b)                            # running status
        if msg and len(msg) == SIZES.get(msg[0] & 0xF0, 1):
            for listener in self.message_listeners:
                listener(list(msg))
            status, ch = msg[0] & 0xF0, (msg[0] & 0x0F) + 1
            if status == 0x90 and msg[2]:
                self._emit(f'Note On   ch {ch:<2}  note {msg[1]:3d}  vel {msg[2]:3d}')
            elif status in (0x80, 0x90):
                self._emit(f'Note Off  ch {ch:<2}  note {msg[1]:3d}')
            else:
                self._emit(' '.join(f'{x:02X}' for x in msg))
            msg[:] = [msg[0]]
