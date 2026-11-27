"""Two 7-segment digits view for the control panel.

The digits are LED registers 5 (left) and 6 (right): panel I/O $8035 / $8036.
SDS6 segment encoding (factory table Lookup_7_segment at $F951):
    A = $40, B = $20, C = $10, D = $08, E = $04, F = $02, G = $01, DP = $80
``digits`` is converted to the control panel's order: bit 0 = a ... bit 6 = g, bit 7 = dp.
"""
from threading import Lock

SDS6_SEGMENT_BITS = (0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01, 0x80)   # a b c d e f g dp


def sds6_to_panel(value):
    return sum(1 << i for i, mask in enumerate(SDS6_SEGMENT_BITS) if value & mask)


class DualSevenSegmentDisplay:
    DIGIT_COUNT = 2
    SEGMENT_NAMES = ("a", "b", "c", "d", "e", "f", "g", "dp")
    LEFT_REGISTER = 5
    RIGHT_REGISTER = 6

    def __init__(self, panel):
        self.panel = panel
        self._lock = Lock()

    @property
    def raw(self):
        return (self.panel.led_register(self.LEFT_REGISTER, persist=True),
                self.panel.led_register(self.RIGHT_REGISTER, persist=True))

    @property
    def digits(self):
        return [sds6_to_panel(v) for v in self.raw]

    @property
    def green_led(self):
        # Not confirmed: shown as the right digit's decimal point.
        return bool(self.raw[1] & 0x80)
