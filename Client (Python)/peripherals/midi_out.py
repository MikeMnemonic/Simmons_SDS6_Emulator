"""Send the SDS6 MIDI OUT to a Windows MIDI output device (default: the built-in
"Microsoft GS Wavetable Synth", a General MIDI player - channel 10 is the GM drum kit).

Uses winmm.dll through ctypes, so no extra package is needed. Only channel messages are
forwarded (notes etc.); clock / start / stop and SysEx are not sent to the synth.
"""
import ctypes
import sys
from ctypes import wintypes


class _MIDIOUTCAPSW(ctypes.Structure):
    _fields_ = [('wMid', wintypes.WORD), ('wPid', wintypes.WORD), ('vDriverVersion', wintypes.UINT),
                ('szPname', wintypes.WCHAR * 32), ('wTechnology', wintypes.WORD),
                ('wVoices', wintypes.WORD), ('wNotes', wintypes.WORD),
                ('wChannelMask', wintypes.WORD), ('dwSupport', wintypes.DWORD)]


def _winmm():
    if sys.platform != 'win32':
        raise OSError('MIDI output to a device is only implemented for Windows (winmm)')
    return ctypes.WinDLL('winmm')


def list_devices():
    winmm = _winmm()
    names = []
    for i in range(winmm.midiOutGetNumDevs()):
        caps = _MIDIOUTCAPSW()
        winmm.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps))
        names.append(caps.szPname)
    return names


class MidiOut:
    def __init__(self, device=None):
        """device: index, part of the device name, or None for the first device."""
        self._winmm = _winmm()
        names = list_devices()
        if not names:
            raise OSError('no MIDI output devices')
        if device is None or device == '':
            index = 0
        elif str(device).isdigit():
            index = int(device)
        else:
            matches = [i for i, n in enumerate(names) if str(device).lower() in n.lower()]
            if not matches:
                raise OSError(f'no MIDI output matching {device!r}; devices: {names}')
            index = matches[0]
        self.name = names[index]
        self._handle = wintypes.HANDLE()
        err = self._winmm.midiOutOpen(ctypes.byref(self._handle), index, 0, 0, 0)
        if err:
            raise OSError(f'midiOutOpen({self.name}) failed, error {err}')

    def send(self, message):
        """Send one channel message (list of 2 or 3 bytes)."""
        if self._handle and message and 0x80 <= message[0] < 0xF0:
            word = message[0] | (message[1] << 8 if len(message) > 1 else 0) | \
                (message[2] << 16 if len(message) > 2 else 0)
            self._winmm.midiOutShortMsg(self._handle, word)

    def close(self):
        if self._handle:
            self._winmm.midiOutReset(self._handle)
            self._winmm.midiOutClose(self._handle)
            self._handle = None
