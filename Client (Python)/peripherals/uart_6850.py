"""Motorola 6850 ACIA on the SDS6 expansion/MIDI PCB ($7000 control/status, $7001 data).

Clock 500 kHz, /16 -> 31250 baud (MIDI). Modelled with byte timing:
  - transmit: TDR + shift register; TDRE clears for one byte time (320 us) when both are busy;
  - receive: bytes arrive one per 320 us; a byte arriving while RDR is still full is lost
    (overrun), as on the real chip.
The SDS6 firmware and SDS6MON both poll the status register (no ACIA interrupt).
"""
from collections import deque
from threading import Lock

BYTE_CYCLES = 320          # 10 bits at 31250 baud, CPU clock 1 MHz


class Uart6850:
    STATUS_RDRF = 0x01
    STATUS_TDRE = 0x02
    STATUS_IRQ = 0x80

    def __init__(self, clock, output_callback=None):
        self.clock = clock                  # callable -> current CPU cycle
        self.output_callback = output_callback
        self.control = 0
        self.tx_tdr_free = 0
        self.tx_shift_free = 0
        self.rx_pending = deque()           # (arrival_cycle, byte)
        self.rdr = None
        self.overruns = 0
        self.loopback = False               # MIDI OUT -> MIDI IN cable
        self._lock = Lock()

    def _rx_update(self):
        now = self.clock()
        with self._lock:
            while self.rx_pending and self.rx_pending[0][0] <= now:
                _, b = self.rx_pending.popleft()
                if self.rdr is None:
                    self.rdr = b
                else:
                    self.overruns += 1

    def read(self, register):
        self._rx_update()
        if register == 0:
            status = self.STATUS_TDRE if self.clock() >= self.tx_tdr_free else 0
            if self.rdr is not None:
                status |= self.STATUS_RDRF | (self.STATUS_IRQ if self.control & 0x80 else 0)
            return status
        value, self.rdr = self.rdr, None
        return 0 if value is None else value

    def write(self, register, value):
        if register == 0:
            self.control = value
            if (value & 0x03) == 0x03:      # master reset
                with self._lock:
                    self.rx_pending.clear()
                self.rdr = None
            return
        now = self.clock()
        start = max(now, self.tx_shift_free)
        self.tx_shift_free = start + BYTE_CYCLES
        self.tx_tdr_free = start
        if self.loopback:
            with self._lock:
                self.rx_pending.append((start + BYTE_CYCLES, value))
        if self.output_callback:
            self.output_callback(value)

    def provide_input(self, data):
        """Queue bytes arriving back to back from now (e.g. a terminal or MIDI source)."""
        if isinstance(data, str):
            data = data.encode('latin-1')
        with self._lock:
            t = self.clock()
            if self.rx_pending:
                t = max(t, self.rx_pending[-1][0])
            for b in data:
                t += BYTE_CYCLES
                self.rx_pending.append((t, b))
