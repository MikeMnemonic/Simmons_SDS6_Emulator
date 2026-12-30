"""The eight tap inputs of the E44/F44 (pre-MIDI) firmware.

Key code: row $FE (row bit 0) of key columns $20-$27; tap n (1-8) = column $20 + n - 1 = voice n
(keymap.TAP). E44/F44 MainLoop (FB25): stopped -> play the voice at once (SH_ClearAllThenSet,
FA40); running -> also toggle it in the current step (TapRecordAndPlay, FA76). The edit loop
(F326) plays it too. The physical inputs on a real unit are not identified (none of the
known panel keys uses row bit 0).

E52/F54 removed the feature: its main loop ignores these codes, and the leftover call in the
edit loop sends a MIDI byte instead.
"""
from threading import Lock

from .keymap import TAP


class TapInputs:
    COUNT = 8

    def __init__(self, panel):
        self.panel = panel
        self._lock = Lock()
        self.codes = [TAP[n][:2] for n in range(1, self.COUNT + 1)]

    @property
    def held(self):
        """Per tap 1-8: True while its key code is held."""
        held = self.panel.pressed()
        return [code in held for code in self.codes]

    def tap(self, n):
        """Press tap n (1-8)."""
        if not 1 <= n <= self.COUNT:
            raise ValueError("Tap number is out of range")
        return self.panel.press(*self.codes[n - 1])
