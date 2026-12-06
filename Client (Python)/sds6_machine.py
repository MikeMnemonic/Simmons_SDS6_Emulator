"""SDS6 machine: NMOS 6502 (py65) + SDS6 bus + interrupts + run control.

Interrupts:
  IRQ  free-running RC oscillator on the main PCB, ~2.5 kHz (every 400 cycles at 1 MHz): a 7404
       ring oscillator (U4A-C, R6 68R, C10 4u7) whose output (U4B pin 4) drives /IRQ directly -
       no latch, and the firmware acknowledges nothing. So /IRQ is a square wave and is LEVEL
       sensitive: the CPU takes an IRQ whenever the line is low and I is clear. A tick that
       arrives inside an NMI or an SEI section is still served if I clears while the line is low.
       A handler that returns while the line is still low is entered again (the factory
       handlers take >= 217 cycles, longer than the low phase, so they never are).
  NMI  VIA 6522 ~IRQ (Timer 2 = the factory step clock), edge triggered
The run thread executes in real time (1 MHz) by default; set realtime=False to run flat out.
"""
import os
import time
from threading import Event, Lock, Thread

from py65.devices.mpu6502 import MPU

from peripherals.panel_io import PanelIO
from peripherals.sds6_bus import SDS6Bus
from peripherals.uart_6850 import Uart6850
from peripherals.via_6522 import Via6522

CPU_HZ = 1_000_000
IRQ_NOMINAL_PERIOD = 400            # cycles: ~2.5 kHz
IRQ_PERIOD = IRQ_NOMINAL_PERIOD     # may be changed (e.g. a fault test's slow / fast oscillator)
IRQ_LOW = 200                       # cycles /IRQ is low per NOMINAL period: 50 % duty
                                    # (--irq-low changes it).
                                    # A changed IRQ_PERIOD keeps the duty: an RC oscillator that runs
                                    # fast or slow keeps its waveform shape.


def irq_low_cycles():
    """Cycles /IRQ stays low after each falling edge, for the current IRQ_PERIOD."""
    return IRQ_LOW * IRQ_PERIOD // IRQ_NOMINAL_PERIOD
# User memory exactly as the firmware leaves it after "Clear Clear Pattern Sequence Song":
# only the header at $0200 (DataValid $A5, list pointers) - everything else zero.
CLEARED_HEADER = (0x0200, bytes([0xA5, 0x00, 0x58, 0x04]))


class SDS6Machine:
    def __init__(self, uart_output=None, board='rev2', slot='pack', midi_expansion=True):
        self.mpu = None
        clock = lambda: self.mpu.processorCycles if self.mpu else 0
        self.panel = PanelIO(clock)
        self.via = Via6522(clock)
        self.via.on_dac_write = self.panel.dac_written
        self.acia = Uart6850(clock, output_callback=uart_output)
        self.bus = SDS6Bus(self.panel, self.via, self.acia, board=board, slot=slot,
                           midi_expansion=midi_expansion)
        self.clear_user_memory()            # a freshly cleared unit, not "CORRUPT"
        self.mpu = MPU(memory=self.bus)
        self.breakpoints = set()
        self.on_stop = None                 # callback(reason) from the run thread
        self.realtime = True
        self.irq_count = 0
        self.nmi_count = 0
        self._next_irq = IRQ_PERIOD         # cycle of the next falling edge of /IRQ
        self._irq_low_until = 0             # /IRQ is low while processorCycles < this
        self._nmi_pending = False
        self._run = Event()
        self._quit = Event()
        self._step_lock = Lock()
        self._thread = None

    # -------------------------------------------------------------- set up
    def load_rom(self, path_or_bytes, address):
        if isinstance(path_or_bytes, (bytes, bytearray)):
            data = path_or_bytes
        else:
            with open(path_or_bytes, 'rb') as f:
                data = f.read()
        self.bus.load_rom(data, address)

    def clear_user_memory(self):
        """Same result as the manual's memory clear (Clear Clear Pattern Sequence Song)."""
        self.bus.ram[0x0200:0x2000] = bytes(0x1E00)
        address, header = CLEARED_HEADER
        self.bus.ram[address:address + len(header)] = header

    def load_ram(self, path):
        """Battery-backed RAM image ($0000-$1FFF) from a previous session.
        A missing file keeps the cleared memory (like a new unit)."""
        if path and os.path.exists(path):
            data = open(path, 'rb').read()
            self.bus.ram[:len(data[:0x2000])] = data[:0x2000]

    def save_ram(self, path):
        if path:
            open(path, 'wb').write(bytes(self.bus.ram))

    def reset(self):
        """6502 reset: PC from $FFFC, I set. RAM keeps its contents (battery)."""
        with self._step_lock:
            m = self.mpu
            m.pc = self.bus[0xFFFC] | self.bus[0xFFFD] << 8
            m.p |= m.INTERRUPT
            m.sp = 0xFF
            self.via.__init__(self.via.clock)          # the VIA is reset by ~RES too
            self.via.on_dac_write = self.panel.dac_written
            self._next_irq = m.processorCycles + IRQ_PERIOD
            self._irq_low_until = 0

    # -------------------------------------------------------------- execution
    def _interrupt(self, vector):
        m = self.mpu
        m.stPushWord(m.pc)
        m.stPush((m.p & ~m.BREAK) | m.UNUSED)
        m.p |= m.INTERRUPT
        m.pc = self.bus[vector] | self.bus[vector + 1] << 8
        m.processorCycles += 7

    def step(self):
        """Execute one instruction, then service a pending NMI / IRQ."""
        with self._step_lock:
            m = self.mpu
            m.step()
            c = m.processorCycles
            if c >= self.via.next_event and self.via.update(c):
                self._nmi_pending = True
            if c >= self._next_irq:                      # /IRQ falls, stays low for a while
                self._irq_low_until = self._next_irq + irq_low_cycles()
                self._next_irq += IRQ_PERIOD
            if self._nmi_pending:
                self._nmi_pending = False
                self.nmi_count += 1
                self._interrupt(0xFFFA)
            elif c < self._irq_low_until and not m.p & m.INTERRUPT:   # level: low and I clear
                self.irq_count += 1
                self._interrupt(0xFFFE)
            return m.pc

    def run_cycles(self, cycles):
        """Run for a number of CPU cycles (stops at breakpoints). Returns 'time' or 'breakpoint'.

        Same behaviour as calling step() repeatedly, written as one tight loop: this is the
        emulator's hot path (py65 alone manages only ~1.4 MHz in CPython).
        """
        m = self.mpu
        via = self.via
        bps = self.breakpoints
        cpu_step = m.step
        irq_vector = 0xFFFE
        end = m.processorCycles + cycles
        with self._step_lock:
            while True:
                c = m.processorCycles
                if c >= end:
                    return 'time'
                cpu_step()
                c = m.processorCycles
                if c >= via.next_event and via.update(c):
                    self._nmi_pending = True
                if c >= self._next_irq:                  # /IRQ falls, stays low for a while
                    self._irq_low_until = self._next_irq + irq_low_cycles()
                    self._next_irq += IRQ_PERIOD
                if self._nmi_pending:
                    self._nmi_pending = False
                    self.nmi_count += 1
                    self._interrupt(0xFFFA)
                elif c < self._irq_low_until and not m.p & m.INTERRUPT:   # level: low and I clear
                    self.irq_count += 1
                    self._interrupt(irq_vector)
                if bps and m.pc in bps:
                    return 'breakpoint'

    # -------------------------------------------------------------- run thread
    def start(self):
        if self._thread is None:
            self._thread = Thread(target=self._loop, name='SDS6 CPU', daemon=True)
            self._thread.start()
        self._run.set()

    def pause(self):
        self._run.clear()

    @property
    def running(self):
        return self._run.is_set()

    def shutdown(self, timeout=2.0):
        """Stop the run thread and wait for it (call before closing outputs / saving RAM)."""
        self._quit.set()
        self._run.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout)

    def _loop(self):
        try:
            self._loop_body()
        except Exception:
            import traceback
            traceback.print_exc()
            self._run.clear()
            if self.on_stop:
                self.on_stop('exception')

    def _loop_body(self):
        slice_cycles = 5_000                # 5 ms of emulated time per slice
        anchor = None                       # (wall time, cycle) of the current real-time run
        while not self._quit.is_set():
            if not self._run.is_set():
                anchor = None
                self._run.wait()
            if self._quit.is_set():
                break
            if anchor is None:
                anchor = (time.perf_counter(), self.mpu.processorCycles)
            reason = self.run_cycles(slice_cycles)
            if reason == 'breakpoint':
                self._run.clear()
                if self.on_stop:
                    self.on_stop('breakpoint')
                continue
            if self.realtime:
                # pace against the wall clock: sleep only when ahead (Windows sleeps overshoot)
                ahead = (self.mpu.processorCycles - anchor[1]) / CPU_HZ - (time.perf_counter() - anchor[0])
                if ahead > 0.002:
                    time.sleep(ahead)
                elif ahead < -0.25:         # too far behind (e.g. host busy): don't race to catch up
                    anchor = (time.perf_counter(), self.mpu.processorCycles)
