"""Function keys (2 rows x 10) for the control panel.

Each key presses its keyboard code from keymap.FUNCTION_KEYS (columns $20-$24).
LEDs: LED register = key column - $20 ($8030-$8034). Each register holds 4 keys as bit
pairs, slot 0..3 = row $7F/$BF/$DF/$EF; red = bit 7-2*slot, green = bit 6-2*slot.
Derived from the firmware and checked against the manual: power-up shows exactly 8 greens
(PROG PLAY CLEAR STORE SHOW TEMPO DUMP LOAD: $55,$40,$00,$10,$14), the pressed key turns
red (PROG $80, STORE $20, SHOW $02, PLAY+SEQ $08/$08) and the next options are green.
"""
from threading import Lock

from .keymap import FUNCTION_KEYS


class KeyboardPeripheral:
    ROWS = 2
    COLUMNS = 10
    SWITCH_COUNT = ROWS * COLUMNS
    SWITCH_CONFIG = [
        # (name, -, -, -, switch colour) - layout of the front panel photo
        ("PROG", None, None, None, "white"),
        ("PLAY", None, None, None, "white"),
        ("CLEAR", None, None, None, "white"),
        ("SEQ", None, None, None, "white"),
        ("START", None, None, None, "yellow"),
        ("EXT\rSH.PATTERN", None, None, None, "white"),
        ("THEN", None, None, None, "white"),
        ("SET\rDYNAM", None, None, None, "white"),
        ("DUMP", None, None, None, "blue"),
        ("ENTER", None, None, None, "white"),
        ("STORE", None, None, None, "white"),
        ("SHOW", None, None, None, "white"),
        ("PATTERN", None, None, None, "white"),
        ("SONG", None, None, None, "white"),
        ("STOP", None, None, None, "yellow"),
        ("LOOP", None, None, None, "white"),
        ("TEMPO", None, None, None, "white"),
        ("TIMES", None, None, None, "white"),
        ("LOAD", None, None, None, "blue"),
        ("ABORT", None, None, None, "red"),
    ]

    def __init__(self, panel):
        self.panel = panel
        self._lock = Lock()
        self.codes = [FUNCTION_KEYS[name][:2] for name, *_ in self.SWITCH_CONFIG]

    @property
    def switches(self):
        held = self.panel.pressed()
        return [code in held for code in self.codes]

    def _led(self, index, green):
        column, rows = self.codes[index]
        slot = 7 - ((0xFF ^ rows).bit_length() - 1)    # row bit 7..4 -> slot 0..3
        bit = 6 - 2 * slot if green else 7 - 2 * slot
        return bool(self.panel.led_register(column - 0x20, persist=True) & (1 << bit))

    @property
    def red_leds(self):
        return [self._led(i, False) for i in range(self.SWITCH_COUNT)]

    @property
    def green_leds(self):
        return [self._led(i, True) for i in range(self.SWITCH_COUNT)]

    def toggle_switch(self, switch_index):
        if not 0 <= switch_index < self.SWITCH_COUNT:
            raise ValueError("Keyboard switch index is out of range")
        return self.panel.press(*self.codes[switch_index])
