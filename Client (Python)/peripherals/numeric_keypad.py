"""Numeric keypad 0-9.

Key codes from the factory digit decoder (KeyToDigit / GetDigitOrEnter): column $25 row bit n
= digit n (1-7), column $26 row $BF = 8, $7F = 9, $DF = 0 (keymap.DIGITS).
"""
from threading import Lock

from .keymap import DIGITS


class NumericKeypad:
    TELEPHONE_LAYOUT = (
        ("1", "2", "3", "4", "5"),
        ("6", "7", "8", "9", "0"),
    )
    # control panel highlight: key_matrix[row][bit] <-> matrix[row] bit
    key_matrix = (("0", "1", "2", "3", "4", "5", "6", "7"),
                  ("8", "9", None, None, None, None, None, None))

    def __init__(self, panel):
        self.panel = panel
        self._lock = Lock()

    @property
    def matrix(self):
        held = self.panel.pressed()
        rows = [0, 0]
        for r, keys in enumerate(self.key_matrix):
            for bit, key in enumerate(keys):
                if key and DIGITS[key][:2] in held:
                    rows[r] |= 1 << bit
        return rows

    def press_key(self, key):
        key = str(key)
        if key not in DIGITS:
            return False
        self.panel.press(*DIGITS[key][:2])
        return True
