"""SDS6MON terminal text out of the 6850 byte stream.

SDS6MON sends its text in SysEx messages, F0 38 <ASCII> F7, so that a PC can receive it on a
MIDI port. unwrap() takes the wrapper off; everything else (other MIDI, the bare ASCII of older
SDS6MON builds) passes through unchanged. Input needs no wrapper: the ROM accepts bare ASCII.
"""
SYSEX_START, SYSEX_END, SIMMONS_ID = 0xF0, 0xF7, 0x38


class TerminalText:
    def __init__(self):
        self._held = False              # F0 seen, waiting for the ID
        self._open = False              # inside a terminal message

    def unwrap(self, b):
        """One byte from the 6850 -> the bytes to show (none, one or two)."""
        if self._held:
            self._held = False
            if b == SIMMONS_ID:
                self._open = True
                return b''
            return bytes((SYSEX_START,)) + self.unwrap(b)
        if b == SYSEX_START:
            self._held, self._open = True, False
            return b''
        if b == SYSEX_END and self._open:
            self._open = False
            return b''
        return bytes((b,))
