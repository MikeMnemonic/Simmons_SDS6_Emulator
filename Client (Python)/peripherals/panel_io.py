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

HOLD_CYCLES = 120_000            # a key press lasts at least 120 ms
HOLD_OFF_CYCLES = 16_000         # bridge an LED "off" gap up to 16 ms (see PanelIO.visible)
MATRIX_HOLD_OFF_CYCLES = 25_000  # matrix: up to 25 ms (the scan cursor is off up to ~15 ms)
DIM_DUTY = 0.30                  # a flashing matrix LED on less than this is drawn dim
DIM_RECENT_CYCLES = 25_000       # ... while it has flashed within the last 25 ms
DIM_STEADY_CYCLES = 750_000      # ... and has kept flashing in place for 0.75 s (loop line); the
                                 #     scan cursor moves on every step (<= ~250 ms at the slowest tempo)
MOVE_CYCLES = 1_000              # a light that goes off this soon after another came on has moved there
FLASH_GAP_CYCLES = 40_000        # an off span longer than this ends a run of flashes
SH_WINDOW_CYCLES = 50            # a S/H samples DAC writes up to 50 us after its strobe. The
                                 # step loop writes the level ~10 us after the strobe; the
                                 # E44/F44 tap routine sets the DAC ~110 us after strobing S/H 7
                                 # (S/H 7 must stay 0) and strobes the voice after the DAC write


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
        # Matrix LED brightness from the duty cycle: per (offset, bit) the last on / off span.
        # The firmware flashes the loop line at a low duty (dim on the real LEDs). The scan
        # cursor can flash at a low duty too, but it moves on every step: only a low-duty flash
        # that stays in place for DIM_STEADY_CYCLES is drawn dim.
        self._flash = {}    # (offset, bit) -> [rise, fall, on_span, off_span, run_start]
        self._moved_at = -MOVE_CYCLES           # cycle of the last matrix light in a new place
        self._strobe_at = -10
        self.driven_column = None
        self._keys = []                         # [start_cycle, end_cycle, column, rows]
        self._lock = Lock()
        self.dip_sync = 0xFF                    # all DIP switches off, SYNC = 1
        self.sh_selected = None                 # S/H line being written
        self.sh_levels = [0] * 16               # held DAC level per S/H line
        self.sh_hits = [0] * 16                 # number of non-zero samples per line
        self.on_sh = None                       # callback(line, level) on every sampled DAC write
        self.on_voice = None                    # callback(line, level) once per strobe, when its
                                                # sampling window ends (the level the line holds)
        self._sh_at = 0                         # cycle of the last S/H strobe
        self._sh_open = False                   # still inside its sampling window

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
        moved = True
        if offset < 0x30:
            # matrix: only a light that starts here after a long dark spell has moved; the
            # repeated flashes of the loop line or a multiplexed hit must not drop the cursor
            moved = bool(self._track_flash(offset, old, value, now))
        held = self._held
        rose = value & ~old
        if rose and moved:
            group = offset >= 0x30                      # matrix $10-$2F | LED registers $30-$37
            if not group:
                self._moved_at = now
            for other in [o for o in held if o != offset and (o >= 0x30) == group]:
                if group:
                    del held[other]                     # the light moved: forget the old place
                else:                                   # matrix: only lights that arrived lately
                                                        # (the cursor), not steady hits / loop line
                    keep = self._steady(other, held[other][0], now)
                    if keep:
                        held[other][0] = keep
                    else:
                        del held[other]
        if rose and offset in held:
            del held[offset]                            # new light here: the bridged bits of
                                                        # the old pattern are not coming back
        fell = old & ~value
        if fell and not rose:                           # only a pure fall can be a blink; a
                                                        # write that also lights new bits is a
                                                        # new pattern (e.g. row 1 -> row 2, a
                                                        # digit 2 -> 3), so the old bits go now
            if offset < 0x30 and now - self._moved_at < MOVE_CYCLES:
                fell = self._steady(offset, fell, now)  # the light has just come on elsewhere
                if not fell:                            # (SDS6MON writes the new column first)
                    return
            h = held.get(offset)
            if h:
                h[0] |= fell
                h[1] = now
            else:
                held[offset] = [fell, now]

    def _steady(self, offset, bits, now):
        """Those of bits that have been flashing in place for DIM_STEADY_CYCLES (matrix)."""
        keep = 0
        for bit in range(8):
            rec = self._flash.get((offset, bit))
            if bits >> bit & 1 and rec and now - rec[4] >= DIM_STEADY_CYCLES:
                keep |= 1 << bit
        return keep

    def visible(self, offset):
        """Displayed bits plus those that went off less than one blink gap ago (for the GUI),
        plus matrix bits that keep flashing at a low duty (drawn dim, see dim_bits)."""
        h = self._held.get(offset)
        bits = self.display[offset]
        if offset < 0x30:
            if h and self.clock() - h[1] < MATRIX_HOLD_OFF_CYCLES:
                bits |= h[0]
            bits |= self.dim_bits(offset)
        elif h and self.clock() - h[1] < HOLD_OFF_CYCLES:
            bits |= h[0]
        return bits

    def _track_flash(self, offset, old, value, now):
        """Update the per-bit flash records; return the bits that start a new run of flashes."""
        changed = old ^ value
        new_run = 0
        for bit in range(8):
            mask = 1 << bit
            if not changed & mask:
                continue
            rec = self._flash.get((offset, bit))
            if rec is None:
                rec = self._flash[(offset, bit)] = [None, None, None, None, now]
                if value & mask:
                    new_run |= mask
            if value & mask:                            # rising
                if rec[1] is not None:
                    rec[3] = now - rec[1]               # off span
                    if rec[3] > FLASH_GAP_CYCLES:
                        rec[4] = now                    # a new run of flashes
                        new_run |= mask
                rec[0] = now
            else:                                       # falling
                if rec[0] is not None:
                    rec[2] = now - rec[0]               # on span
                rec[1] = now
        return new_run

    def dim_bits(self, offset):
        """Matrix bits flashing in place with an on-duty below DIM_DUTY (the loop line)."""
        now = self.clock()
        bits = 0
        for bit in range(8):
            rec = self._flash.get((offset, bit))
            if not rec or rec[0] is None or rec[2] is None or rec[3] is None:
                continue
            if now - rec[0] > DIM_RECENT_CYCLES or now - rec[4] < DIM_STEADY_CYCLES:
                continue                                # not flashing any more / not (yet) in place
            if rec[2] / (rec[2] + rec[3]) < DIM_DUTY:
                bits |= 1 << bit
        return bits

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
        self._finish_sh()
        self.sh_selected = line
        self.sh_levels[line] = dac
        self._sh_at = self.clock()
        self._sh_open = True

    def dac_written(self, value):
        """DAC write shortly after a S/H strobe: that line samples the new level. A write more
        than SH_WINDOW_CYCLES after the strobe is not sampled (the line holds its level)."""
        line = self.sh_selected
        if line is None:
            return
        if self._sh_open and self.clock() - self._sh_at > SH_WINDOW_CYCLES:
            self._finish_sh()
        if not self._sh_open:
            return
        self.sh_levels[line] = value
        if value:
            self.sh_hits[line] += 1
        if self.on_sh:
            self.on_sh(line, value)

    def _finish_sh(self):
        """The sampling window of the selected line is over: report its level (on_voice)."""
        if self._sh_open:
            self._sh_open = False
            if self.on_voice:
                self.on_voice(self.sh_selected, self.sh_levels[self.sh_selected])

    # -------------------------------------------------------------- inputs from the GUI
    def press(self, column, rows, hold_cycles=HOLD_CYCLES):
        """Hold key (column, active-low row mask) for hold_cycles from now. Returns the press,
        for hold() / release()."""
        now = self.clock()
        key = [now, now + hold_cycles, column, rows & 0xFF]
        with self._lock:
            self._keys.append(key)
        return key

    def hold(self, key):
        """Keep a press down until release() (mouse button held on a key)."""
        with self._lock:
            key[1] = float('inf')

    def release(self, key):
        """End a held press, but not before HOLD_CYCLES (the firmware debounces the keys)."""
        with self._lock:
            key[1] = max(key[0] + HOLD_CYCLES, self.clock())

    def pressed(self):
        """Currently held keys as a set of (column, rows)."""
        now = self.clock()
        with self._lock:
            return {(c, r) for s, e, c, r in self._keys if s <= now < e}

    # -------------------------------------------------------------- views for the GUI
    def matrix_dim(self):
        """Per matrix column: the bits to draw dim (low-duty flashing, e.g. the loop line)."""
        return [self.dim_bits(0x10 + i) for i in range(16)] + [self.dim_bits(0x20 + i) for i in range(16)]

    def matrix_columns(self, persist=False):
        get = self.visible if persist else self.display.__getitem__
        return [get(0x10 + i) for i in range(16)] + [get(0x20 + i) for i in range(16)]

    def led_register(self, j, persist=False):
        return self.visible(0x30 + j) if persist else self.display[0x30 + j]
