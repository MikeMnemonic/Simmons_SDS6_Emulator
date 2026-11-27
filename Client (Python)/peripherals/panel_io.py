"""SDS6 front panel I/O block: ~DISPLAY decode ($8000-$8FFF, mirror $C000-$CFFF).

Confirmed from the factory firmware (E52/F54) and the main PCB schematic:

  write $8010+i  i = 0..15   matrix column i       (bit 7 = top row = channel 1)
  write $8020+i  i = 0..15   matrix column 16+i
  write $8030+j  j = 0..7    LED / 7-segment register j (5 = left digit, 6 = right digit)
  write $8038                key-scan strobe (factory writes 0 before driving a column)
  key scan: write 0 to $8010+c (c = 0..$27) drives keyboard column c, then read the rows:
       $8008 for columns $00-$0F, $8004 for $10-$1F, $8000 for $20-$27  (active low, $FF = none)
  write $8090+n  n = 0..15   ANAL_ENABLE: sample/hold strobe n (the DAC level is sampled)
  read  $D000 / $9000        RESET_COUNTERS: D0 = SYNC_Y_N, D1 = SW1-3, D2 = SW1-2, D3 = SW1-1
"""
from threading import Lock

HOLD_CYCLES = 120_000            # a GUI key press is held 120 ms
HOLD_OFF_CYCLES = 16_000         # bridge an LED "off" gap up to 16 ms (see PanelIO.visible)


class PanelIO:
    def __init__(self, clock):
        self.clock = clock                      # callable -> current CPU cycle
        self.latch = bytearray(0x40)            # $8000-$803F display registers as written
        self.display = bytearray(0x40)          # same, without the key-scan column drives
        # LED persistence (what the eye sees). The firmware flashes the scan line (~6 ms on
        # every ~16 ms); a 50 ms GUI snapshot of `display` alone catches it at random.
        # Bits that just went off are held for one blink gap (_held: offset -> [bits, cycle]);
        # a rising bit elsewhere in the same group (matrix / LEDs) means the light has moved,
        # so the other holds are dropped at once - no doubled scan line.
        self._held = {}
        self._strobe_at = -10
        self.driven_column = None
        self._keys = []                         # [start_cycle, end_cycle, column, rows]
        self._lock = Lock()
        self.dip_sync = 0xFF                    # all DIP switches off, SYNC = 1
        self.sh_selected = None                 # S/H line being written
        self.sh_levels = [0] * 16               # held DAC level per S/H line
        self.sh_hits = [0] * 16                 # number of non-zero samples per line
        self.on_sh = None                       # callback(line, level)

    # -------------------------------------------------------------- display / scan writes
    def write_display(self, offset, value):
        now = self.clock()
        if offset == 0x38:
            self._strobe_at = now
            self.latch[offset] = value
            return
        self.latch[offset] = value
        if 0x10 <= offset < 0x38 and value == 0 and now - self._strobe_at < 40:
            self.driven_column = offset - 0x10          # key scan: column drive, not a pixel
            return
        old = self.display[offset]
        self.display[offset] = value
        if old == value:
            return
        held = self._held
        rose = value & ~old
        if rose:
            group = offset >= 0x30                      # matrix $10-$2F | LED registers $30-$37
            for other in [o for o in held if o != offset and (o >= 0x30) == group]:
                del held[other]                         # the light moved: forget the old place
            if offset in held:
                held[offset][0] &= ~value
        fell = old & ~value
        if fell:
            h = held.get(offset)
            if h:
                h[0] |= fell
                h[1] = now
            else:
                held[offset] = [fell, now]

    def visible(self, offset):
        """Displayed bits plus those that went off less than one blink gap ago (for the GUI)."""
        h = self._held.get(offset)
        if h and self.clock() - h[1] < HOLD_OFF_CYCLES:
            return self.display[offset] | h[0]
        return self.display[offset]

    def read_rows(self, port):
        """port = address & $0C: $08 columns 0-$0F, $04 columns $10-$1F, $00 columns $20-$27."""
        col = self.driven_column
        if col is None:
            return 0xFF
        expected = 0x08 if col < 0x10 else 0x04 if col < 0x20 else 0x00
        if port != expected:
            return 0xFF
        now = self.clock()
        value = 0xFF
        with self._lock:
            self._keys = [k for k in self._keys if k[1] > now]
            for start, end, c, rows in self._keys:
                if c == col and start <= now:
                    value &= rows
        return value

    # -------------------------------------------------------------- sample / holds
    def write_sh(self, line, dac):
        self.sh_selected = line
        self.sh_levels[line] = dac

    def dac_written(self, value):
        """DAC write while a S/H line is selected: that line samples the new level."""
        line = self.sh_selected
        if line is None:
            return
        self.sh_levels[line] = value
        if value:
            self.sh_hits[line] += 1
        if self.on_sh:
            self.on_sh(line, value)

    # -------------------------------------------------------------- inputs from the GUI
    def press(self, column, rows, hold_cycles=HOLD_CYCLES):
        """Hold key (column, active-low row mask) for hold_cycles from now."""
        now = self.clock()
        with self._lock:
            self._keys.append([now, now + hold_cycles, column, rows & 0xFF])

    def pressed(self):
        """Currently held keys as a set of (column, rows)."""
        now = self.clock()
        with self._lock:
            return {(c, r) for s, e, c, r in self._keys if s <= now < e}

    # -------------------------------------------------------------- views for the GUI
    def matrix_columns(self, persist=False):
        get = self.visible if persist else self.display.__getitem__
        return [get(0x10 + i) for i in range(16)] + [get(0x20 + i) for i in range(16)]

    def led_register(self, j, persist=False):
        return self.visible(0x30 + j) if persist else self.display[0x30 + j]
