"""MOS 6522 VIA as used on the SDS6 main PCB (U12, $8080-$808F).

SDS6 wiring (main PCB schematic, DAC sheet):
  PA0-PA7  -> ZN425 8-bit DAC (U11). The DAC output is the "ANAL" hit level for the
              sample/holds and one input of the LM311 comparator (U10).
  PB7      <- LM311 output: 1 when the TEMPO pot voltage >= DAC (successive-approximation ADC).
  ~IRQ     -> CPU ~NMI (via the expansion PCB). The factory firmware uses Timer 2 as the
              step clock (IER = $A0).
Only what the SDS6 firmware and the SDS6MON test monitor use is modelled:
ORA/ORB, DDRs, Timer 1 (one shot / free running), Timer 2 (one shot), IFR, IER, ACR.

Timers are kept as absolute expiry cycles (deadlines), so the CPU loop only has to compare
the cycle counter with ``next_event`` - the counters are computed when read.
"""

NEVER = float('inf')


class Via6522:
    ORB, ORA, DDRB, DDRA, T1C_L, T1C_H, T1L_L, T1L_H, T2C_L, T2C_H, SR, ACR, PCR, IFR, IER, ORA_NH = range(16)
    IRQ_T1 = 0x40
    IRQ_T2 = 0x20

    def __init__(self, clock=lambda: 0):
        self.clock = clock          # callable -> current CPU cycle
        self.reg = bytearray(16)
        self.t1_at = None           # cycle at which T1 times out (None = stopped)
        self.t2_at = None
        self.ifr = 0
        self.ier = 0
        self.dac = 0                # port A output = DAC value
        self.tempo_pot = 0x80       # TEMPO pot position 0..255 (comparator input)
        self.on_dac_write = None    # callback(value) - used by the sample/hold model
        self.next_event = NEVER     # earliest cycle at which update() has something to do
        self._edge = False          # ~IRQ became active through a register write

    # -------------------------------------------------------------- helpers
    def _remaining(self, at):
        return 0 if at is None else max(0, at - self.clock() - 1)

    def _irq_active(self):
        return bool(self.ifr & self.ier & 0x7F)

    def _schedule(self):
        nxt = min(a for a in (self.t1_at, self.t2_at, NEVER) if a is not None)
        self.next_event = 0 if self._edge else nxt

    def _set_flags(self, change):
        before = self._irq_active()
        change()
        if self._irq_active() and not before:
            self._edge = True
        self._schedule()

    # -------------------------------------------------------------- CPU access
    def read(self, r):
        if r == self.ORB:
            # PB7 = comparator: 1 when pot >= DAC. Other PB pins read back the output latch.
            pb7 = 0x80 if self.tempo_pot >= self.dac else 0x00
            return pb7 | (self.reg[self.ORB] & 0x7F & self.reg[self.DDRB])
        if r in (self.ORA, self.ORA_NH):
            return self.dac
        if r == self.T1C_L:
            self.update(self.clock())
            self.ifr &= ~self.IRQ_T1
            return self._remaining(self.t1_at) & 0xFF
        if r == self.T1C_H:
            return (self._remaining(self.t1_at) >> 8) & 0xFF
        if r == self.T2C_L:
            self.update(self.clock())
            self.ifr &= ~self.IRQ_T2
            return self._remaining(self.t2_at) & 0xFF
        if r == self.T2C_H:
            # after a time-out the counter keeps running down from $FFFF
            return 0xFF if self.t2_at is None else (self._remaining(self.t2_at) >> 8) & 0xFF
        if r == self.IFR:
            self.update(self.clock())
            return self.ifr | (0x80 if self._irq_active() else 0)
        if r == self.IER:
            return self.ier | 0x80
        return self.reg[r]

    def write(self, r, v):
        self.reg[r] = v
        now = self.clock()
        if r in (self.ORA, self.ORA_NH):
            self.dac = v
            if self.on_dac_write:
                self.on_dac_write(v)
        elif r == self.T1C_L:                   # writes the low latch
            self.reg[self.T1L_L] = v
        elif r == self.T1C_H:                   # latch high, load counter, start, clear flag
            self.reg[self.T1L_H] = v
            self.t1_at = now + (self.reg[self.T1L_L] | v << 8) + 1
            self.ifr &= ~self.IRQ_T1
            self._schedule()
        elif r == self.T1L_H:
            self.ifr &= ~self.IRQ_T1
        elif r == self.T2C_H:                   # load from the low latch + high byte, start
            self.t2_at = now + (self.reg[self.T2C_L] | v << 8) + 1
            self.ifr &= ~self.IRQ_T2
            self._schedule()
        elif r == self.IFR:
            self.ifr &= ~(v & 0x7F)
        elif r == self.IER:
            def change():
                if v & 0x80:
                    self.ier |= v & 0x7F
                else:
                    self.ier &= ~(v & 0x7F)
            self._set_flags(change)

    # -------------------------------------------------------------- time
    def update(self, now):
        """Process time-outs up to cycle ``now``. Returns True for a new ~IRQ (NMI) edge."""
        before = self._irq_active()
        edge, self._edge = self._edge, False
        if self.t1_at is not None and now >= self.t1_at:
            self.ifr |= self.IRQ_T1
            if self.reg[self.ACR] & 0x40:       # free running: reload from the latches
                period = (self.reg[self.T1L_L] | self.reg[self.T1L_H] << 8) + 2
                while self.t1_at <= now:
                    self.t1_at += period
            else:
                self.t1_at = None
        if self.t2_at is not None and now >= self.t2_at:
            self.ifr |= self.IRQ_T2
            self.t2_at = None
        self._schedule()
        return edge or (self._irq_active() and not before)
