"""Low-latency drum sounds for the SDS6 voices (--voices).

The Microsoft GS Wavetable Synth (MIDI) adds a large output delay. Here each voice has its own
winmm waveOut channel (Windows mixes them) and pre-rendered sounds at 8 velocity steps, so a
hit is only a waveOutReset + waveOutWrite of a ready buffer, done on a worker thread (the CPU
thread never waits). A new hit on a voice cuts its previous sound, like a drum voice retrigger.

The sounds are the General MIDI Standard kit notes of voice_out.GM_NOTES, read from the Windows
GM sound bank gm.dls (gm_dls.py) - the samples the GS synth plays, at its velocity curve. If
gm.dls cannot be read, simple synthesised drums (pitch-swept sines and noise) are used instead.
"""
import ctypes
import math
import queue
import random
import struct
import sys
import threading
from ctypes import wintypes

RATE = 22050
LEVELS = 8                                    # velocity steps per voice


class _WAVEFORMATEX(ctypes.Structure):
    _fields_ = [('wFormatTag', wintypes.WORD), ('nChannels', wintypes.WORD),
                ('nSamplesPerSec', wintypes.DWORD), ('nAvgBytesPerSec', wintypes.DWORD),
                ('nBlockAlign', wintypes.WORD), ('wBitsPerSample', wintypes.WORD),
                ('cbSize', wintypes.WORD)]


class _WAVEHDR(ctypes.Structure):
    pass


_WAVEHDR._fields_ = [('lpData', ctypes.c_void_p), ('dwBufferLength', wintypes.DWORD),
                     ('dwBytesRecorded', wintypes.DWORD), ('dwUser', ctypes.c_void_p),
                     ('dwFlags', wintypes.DWORD), ('dwLoops', wintypes.DWORD),
                     ('lpNext', ctypes.c_void_p), ('reserved', ctypes.c_void_p)]


# ------------------------------------------------------------------ sound design
def _env(t, decay):
    return math.exp(-t / decay)


def _render(voice, rnd):
    """Float samples (-1..1) for SDS6 voice 0-7."""
    def sweep(f0, f1, k, decay, length, noise=0.0):
        out, phase = [], 0.0
        for i in range(int(length * RATE)):
            t = i / RATE
            f = f1 + (f0 - f1) * math.exp(-t * k)
            phase += 2 * math.pi * f / RATE
            s = math.sin(phase) * _env(t, decay)
            if noise:
                s += noise * (rnd.random() * 2 - 1) * _env(t, decay * 0.3)
            out.append(s)
        return out

    def hat(decay, length):
        out, prev = [], 0.0
        for i in range(int(length * RATE)):
            n = rnd.random() * 2 - 1
            out.append((n - prev) * 0.6 * _env(i / RATE, decay))   # crude high-pass
            prev = n
        return out

    if voice == 0:                                                  # bass drum
        return sweep(150, 48, 30, 0.30, 0.6)
    if voice == 1:                                                  # snare
        tone = sweep(220, 180, 20, 0.08, 0.3)
        return [0.5 * s + 0.7 * (rnd.random() * 2 - 1) * _env(i / RATE, 0.09)
                for i, s in enumerate(tone)]
    if voice == 2:                                                  # rim shot
        return sweep(1700, 1500, 50, 0.012, 0.06, noise=0.4)
    if voice in (3, 4, 5):                                          # hi / med / low tom
        f = (260, 190, 135)[voice - 3]
        return sweep(f * 1.5, f, 18, 0.28, 0.7)
    if voice == 6:                                                  # closed hi-hat
        return hat(0.035, 0.15)
    return hat(0.25, 0.8)                                           # hi-hat open


def _pcm(samples, gain):
    g = gain * 32767
    return struct.pack('<%dh' % len(samples),
                       *(max(-32767, min(32767, int(s * g))) for s in samples))


def _velocity_gain(step):
    """Velocity step 0..LEVELS-1 -> amplitude, as the GS synth plays MIDI velocity = DAC level / 2
    (DLS default curve: amplitude = (velocity / 127) ** 2)."""
    level = (step + 0.5) * 256 / LEVELS
    return min(1.0, (level / 2 / 127) ** 2)


def load_sounds():
    """-> (8 float sample lists, source name): the GM Standard kit from gm.dls, or the
    synthesised fallback when the bank cannot be read."""
    from .gm_dls import drum_sounds
    from .voice_out import GM_NOTES
    try:
        return drum_sounds(GM_NOTES), 'gm.dls'
    except (OSError, KeyError, struct.error, IndexError):
        rnd = random.Random(6)
        return [[s * 0.9 for s in _render(v, rnd)] for v in range(8)], 'synthesised'


class DrumSynth:
    """voice(line, level) -> plays SDS6 voice line (0-7) at DAC level 1-255."""

    def __init__(self):
        if sys.platform != 'win32':
            raise OSError('built-in drum sounds use winmm (Windows only)')
        self._winmm = ctypes.WinDLL('winmm')
        sounds, self.source = load_sounds()
        fmt = _WAVEFORMATEX(1, 1, RATE, RATE * 2, 2, 16, 0)
        self._handles, self._bufs, self._hdrs = [], [], []
        for voice in range(8):
            h = wintypes.HANDLE()
            err = self._winmm.waveOutOpen(ctypes.byref(h), 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0)
            if err:
                self.close()
                raise OSError(f'waveOutOpen failed, error {err}')
            self._handles.append(h)
            base = sounds[voice]
            hdrs = []
            for level in range(LEVELS):
                data = ctypes.create_string_buffer(_pcm(base, _velocity_gain(level)))
                hdr = _WAVEHDR(ctypes.cast(data, ctypes.c_void_p), len(data.raw) - 1, 0, None, 0, 0, None, None)
                self._winmm.waveOutPrepareHeader(h, ctypes.byref(hdr), ctypes.sizeof(hdr))
                self._bufs.append(data)
                hdrs.append(hdr)
            self._hdrs.append(hdrs)
        self._queue = queue.SimpleQueue()
        self._thread = threading.Thread(target=self._worker, name='SDS6 drums', daemon=True)
        self._thread.start()

    def __call__(self, line, level):
        if line < 8 and level:
            self._queue.put((line, min(LEVELS - 1, level * LEVELS // 256)))

    def _worker(self):
        while True:
            item = self._queue.get()
            if item is None:
                return
            line, step = item
            h = self._handles[line]
            self._winmm.waveOutReset(h)                    # retrigger: stop the previous hit
            hdr = self._hdrs[line][step]
            self._winmm.waveOutWrite(h, ctypes.byref(hdr), ctypes.sizeof(hdr))

    def close(self):
        if getattr(self, '_queue', None) is not None:
            self._queue.put(None)
            self._thread.join(1)
            self._queue = None
        for h, hdrs in zip(self._handles, self._hdrs + [[]] * 8):
            self._winmm.waveOutReset(h)
            for hdr in hdrs:
                self._winmm.waveOutUnprepareHeader(h, ctypes.byref(hdr), ctypes.sizeof(hdr))
            self._winmm.waveOutClose(h)
        self._handles = []
