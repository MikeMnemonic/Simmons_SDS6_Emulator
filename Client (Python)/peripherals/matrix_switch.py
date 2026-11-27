"""Matrix step buttons: 32 columns x 8 channel rows.

A step button press is keyboard column 0-31 with the active-low row of the selected
channel (bit 7 = channel 1 = top row, as the LED matrix). The factory firmware toggles
those bits of MatrixBuffer[step] (sub_FA38).
The vertical buttons select the channel (row bit 0 = bottom .. 7 = top).
"""
from threading import Lock


class MatrixSwitch:
    WIDTH = 32
    HEIGHT = 8

    def __init__(self, panel):
        self.panel = panel
        self.selected_vertical = 7          # top row = channel 1
        self._lock = Lock()

    @property
    def horizontal(self):
        held = {c for c, _ in self.panel.pressed() if c < self.WIDTH}
        return [c in held for c in range(self.WIDTH)]

    def press_horizontal(self, column):
        if not 0 <= column < self.WIDTH:
            raise ValueError("Horizontal switch column is out of range")
        self.panel.press(column, 0xFF ^ (1 << self.selected_vertical))

    def select_vertical(self, row):
        if not 0 <= row < self.HEIGHT:
            raise ValueError("Vertical switch row is out of range")
        with self._lock:
            self.selected_vertical = row
