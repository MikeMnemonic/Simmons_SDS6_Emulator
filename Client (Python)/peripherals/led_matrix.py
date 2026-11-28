"""LED matrix view (32 columns x 8 rows) for the control panel.

The firmware writes the matrix through the panel I/O registers $8010-$801F (columns 1-16)
and $8020-$802F (columns 17-32). Bit 7 is the top LED (channel 1), bit 0 the bottom.
"""
from threading import Lock


class LedMatrixDisplay:
    WIDTH = 32
    HEIGHT = 8

    def __init__(self, panel):
        self.panel = panel
        self._lock = Lock()

    @property
    def columns(self):
        return self.panel.matrix_columns(persist=True)     # as the eye sees the flashing scan line

    @property
    def dim(self):
        """Per column: bits lit only dimly (the firmware flashes the loop line at ~14 % duty)."""
        return self.panel.matrix_dim()
