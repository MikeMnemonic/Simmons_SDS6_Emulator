"""Headless hardware tests: the factory firmware and the SDS6MON test monitor on SDS6Machine.

  .venv\\Scripts\\python -m unittest discover -s tests -v

SDS6MON tests need the monitor image; set SDS6MON_BIN or keep the default SVN build path.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sds6_machine import SDS6Machine                      # noqa: E402
from peripherals import keymap                            # noqa: E402
from peripherals.sds6_bus import SDS6Bus                  # noqa: E402
from peripherals.seven_segment import sds6_to_panel       # noqa: E402
from peripherals.terminal_text import TerminalText        # noqa: E402

ROOT = os.path.dirname(HERE)
E52, F54 = os.path.join(ROOT, 'E52.bin'), os.path.join(ROOT, 'F54.bin')
SDS6MON = os.environ.get('SDS6MON_BIN',
                         r'C:\Projects\Sandboxes\SVN\Simmons_SDS6\trunk\Test\SDS6MON\Project\SDS6MON.bin')
MS = 1000


def press(m, name, ms=150):
    code = keymap.FUNCTION_KEYS.get(name) or keymap.DIGITS.get(name)
    m.panel.press(code[0], code[1])
    m.run_cycles(ms * MS)


def terminal_into(out):
    """uart_output callback that collects SDS6MON's text, without its SysEx wrapper, in out."""
    text = TerminalText()
    return lambda b: out.extend(text.unwrap(b))


class TerminalWrapper(unittest.TestCase):
    def test_unwrap(self):
        out = bytearray()
        feed = terminal_into(out)
        for b in b'\xF0\x38Hi\r\xF7' b'old' b'\x99\x24\x40' b'\xF0\x7D\x01\xF7' b'\xF0\x38> \xF7':
            feed(b)
        self.assertEqual(out, b'Hi\rold\x99\x24\x40\xF0\x7D\x01\xF7> ')


class MatrixPersistence(unittest.TestCase):
    def test_moving_line_is_not_doubled(self):
        """A line that moves shows in one place, whichever column is written first."""
        from peripherals.panel_io import PanelIO
        for order in (range(39, -1, -1), range(40)):
            now = [0]
            panel = PanelIO(lambda: now[0])
            for step in range(70):
                for x in order:
                    panel.write_display(0x10 + x, 0xFF if x == step % 32 else 0)
                    now[0] += 14
                for _ in range(80):
                    lit = [c for c, v in enumerate(panel.matrix_columns(persist=True)) if v]
                    self.assertEqual(lit, [step % 32])
                    now[0] += 1000

    def test_blinking_line_is_bridged(self):
        from peripherals.panel_io import PanelIO
        now = [0]
        panel = PanelIO(lambda: now[0])
        for _ in range(10):                                       # 6 ms on, 10 ms off
            for value, ms in ((0xFF, 6), (0, 10)):
                panel.write_display(0x15, value)
                for _ in range(ms):
                    self.assertEqual(panel.matrix_columns(persist=True)[5], 0xFF)
                    now[0] += 1000


class MouseHold(unittest.TestCase):
    def test_key_is_down_while_the_button_is_held(self):
        import tkinter as tk
        from unittest import mock
        from dap_server import SDS6DebugServer
        server = SDS6DebugServer()
        gui, panel, mpu = server.control_panel, server.machine.panel, server.machine.mpu
        with mock.patch.object(tk.Misc, 'mainloop'):
            gui.run()
        if gui._root is None:
            self.skipTest('no display')
        self.addCleanup(gui._root.destroy)
        c = gui._c
        gui._root.update()                                         # drawn: items can be hit
        led = [sum(v) / 2 for v in zip(*(lambda b: (b[:2], b[2:]))(c.coords(gui._matrix_leds[2][4][1])))]
        for x, y, key in [
                (*c.coords(gui._keyboard_faces[0][0])[:2], keymap.FUNCTION_KEYS['PROG'][:2]),
                (*c.coords(gui._keypad_faces['5'][0])[:2], keymap.DIGITS['5'][:2]),
                (*led, (4, 0xFF ^ 0x20))]:                         # row 3 from the top, step 5
            x, y = int(x) + 3, int(y) + 3
            for held in (1_000, 2_000_000):                        # a quick click, a long hold
                c.event_generate('<Motion>', x=x, y=y)
                gui._root.update()
                c.event_generate('<Button-1>', x=x, y=y)
                mpu.processorCycles += held
                self.assertEqual(panel.pressed(), {key})
                c.event_generate('<ButtonRelease-1>', x=x, y=y)
                if held < 120_000:
                    self.assertEqual(panel.pressed(), {key})       # at least 120 ms
                    mpu.processorCycles += 120_000
                self.assertEqual(panel.pressed(), set())


class IrqLevel(unittest.TestCase):
    """/IRQ is the RC oscillator's square wave, level sensitive (low IRQ_LOW of IRQ_PERIOD cycles).

    Synthetic ROM: reset -> SEI, delay loop of N x 5 cycles, CLI, idle. The IRQ handler is
    INC $10 / RTI (18 cycles with the entry), shorter than the low phase."""

    def machine(self, delay_loops):
        import sds6_machine
        rom = bytearray([0xFF]) * 0x2000
        code = [0xA2, 0xFF, 0x9A, 0x78,                  # LDX #$FF  TXS  SEI
                0xA0, delay_loops, 0x88, 0xD0, 0xFD,     # LDY #n  loop: DEY  BNE loop
                0x58, 0x4C, 0x0A, 0xE0]                  # CLI  JMP *
        rom[0:len(code)] = code
        rom[0x100:0x104] = [0xE6, 0x10, 0x40, 0x40]      # $E100 IRQ: INC $10 RTI; $E103 NMI: RTI
        rom[0x1FFA:0x2000] = [0x03, 0xE1, 0x00, 0xE0, 0x00, 0xE1]
        m = SDS6Machine()
        m.load_rom(bytes(rom), 0xE000)
        m.reset()
        return m, m.mpu.processorCycles, sds6_machine

    def first_irq(self, m, start, limit=2000):
        while m.mpu.processorCycles - start < limit:
            m.step()
            if m.irq_count:
                return m.mpu.processorCycles - start
        return None

    def test_masked_tick_served_while_line_low(self):
        m, start, sm = self.machine(100)                 # CLI at ~509: after the edge (400),
        t = self.first_irq(m, start)                     # before the line rises (600)
        self.assertTrue(sm.IRQ_PERIOD <= t < sm.IRQ_PERIOD + sm.IRQ_LOW, t)

    def test_masked_tick_lost_after_line_high(self):
        m, start, sm = self.machine(130)                 # CLI at ~659: the line is high again
        t = self.first_irq(m, start)
        self.assertTrue(2 * sm.IRQ_PERIOD <= t < 2 * sm.IRQ_PERIOD + sm.IRQ_LOW, t)

    def test_short_handler_reenters_while_low(self):
        m, start, sm = self.machine(1)
        m.run_cycles(2 * sm.IRQ_PERIOD)                  # settle; then count one whole period
        n0 = m.irq_count
        m.run_cycles(sm.IRQ_PERIOD)
        per_period = m.irq_count - n0
        self.assertGreater(per_period, 5)                # ~200 / 20 cycles per handler pass
        # every entry ran the handler (the last one may stop before its INC)
        self.assertIn(m.bus.ram[0x10], (m.irq_count & 0xFF, (m.irq_count - 1) & 0xFF))


class FactoryFirmware(unittest.TestCase):
    def setUp(self):
        self.m = SDS6Machine()
        self.m.load_rom(E52, 0xE000)
        self.m.load_rom(F54, 0xF000)
        # valid, empty user memory (else the firmware first flashes "E2" for ~3 s)
        self.m.bus.ram[0x200:0x204] = bytes([0xA5, 0x00, 0x58, 0x04])
        self.m.reset()
        self.m.run_cycles(1500 * MS)

    def led(self, j):
        return self.m.panel.led_register(j)

    def test_boot_and_interrupts(self):
        m = self.m
        irq0, nmi0, c0 = m.irq_count, m.nmi_count, m.mpu.processorCycles
        m.run_cycles(1000 * MS)
        irq_rate = (m.irq_count - irq0) * 1e6 / (m.mpu.processorCycles - c0)
        self.assertTrue(2400 < irq_rate < 2600, irq_rate)          # RC oscillator ~2.5 kHz
        self.assertGreater(m.nmi_count - nmi0, 0)                  # VIA T2 step clock -> NMI
        self.assertEqual(m.via.reg[m.via.DDRA], 0xFF)              # DAC port set up
        self.assertEqual(self.led(0), 0x55)                        # MainInit LED pattern (E035)

    def test_play_pattern_keys(self):
        press(self.m, 'PROG')                                      # $20/$7F -> E800
        self.assertEqual(self.led(0), 0x80)
        press(self.m, 'PATTERN')                                   # $21/$BF -> E847
        self.assertEqual(self.led(0), 0x90)

    def test_key_leds_match_manual(self):
        from peripherals.keyboard import KeyboardPeripheral
        kb = KeyboardPeripheral(self.m.panel)
        names = [c[0] for c in kb.SWITCH_CONFIG]
        lit = lambda leds: {n for n, on in zip(names, leds) if on}
        # manual "Switching on": Program Play Clear Store Show Tempo Dump Load glow green
        self.assertEqual(lit(kb.green_leds),
                         {'PROG', 'PLAY', 'CLEAR', 'STORE', 'SHOW', 'TEMPO', 'DUMP', 'LOAD'})
        self.assertEqual(lit(kb.red_leds), set())
        for key in ('PROG', 'SHOW', 'CLEAR'):              # the pressed key turns red
            press(self.m, 'ABORT')
            press(self.m, key)
            self.assertIn(key, lit(kb.red_leds), key)
        press(self.m, 'ABORT')
        press(self.m, 'PROG')                              # PROG offers PATTERN SEQ SONG (+ ABORT)
        self.assertTrue({'PATTERN', 'SEQ', 'SONG', 'ABORT'} <= lit(kb.green_leds))

    def test_keypad_901_loads_pattern_01(self):
        """Keypad 0 is column $26 row $DF: 9-0-1 scrolls to 01 (PROG PATTERN NN ENTER = edit NN)."""
        m = self.m
        m.panel.press(*keymap.matrix_key(0, 1))                   # pattern 01: channel 1, step 1
        m.run_cycles(300 * MS)
        for k in ('STORE', 'PATTERN', '0', '1', 'ENTER', 'ABORT'):
            press(m, k, 400)
        self.assertEqual(m.bus.ram[0x40], 0x00)                  # matrix cleared by ABORT
        for k in ('PROG', 'PATTERN', '9', '0', '1'):
            press(m, k, 400)
        self.assertEqual((m.bus.ram[0x11], m.bus.ram[0x12]), (0, 1))   # MS/LS digit: 01
        press(m, 'ENTER', 400)
        self.assertEqual(m.bus.ram[0x40], 0x80)                  # pattern 01 loaded

    def test_matrix_step_button(self):
        self.m.panel.press(*keymap.matrix_key(5, 1))               # step 6, channel 1
        self.m.run_cycles(300 * MS)
        self.assertTrue(self.m.panel.matrix_columns()[5] & 0x80)
        self.assertTrue(self.m.bus.ram[0x40 + 5] & 0x80)           # MatrixBuffer[5]

    def test_tempo_pot(self):
        self.m.panel.press(*keymap.matrix_key(0, 1))               # pattern edit: sequencer runs
        self.m.run_cycles(300 * MS)
        self.m.via.tempo_pot = 0x60
        self.m.run_cycles(1500 * MS)
        self.assertTrue(abs(self.m.bus.ram[0x10] - 0x60) <= 1, hex(self.m.bus.ram[0x10]))


E44, F44 = os.path.join(ROOT, 'E44.bin'), os.path.join(ROOT, 'F44.bin')


@unittest.skipUnless(os.path.exists(E44), 'E44/F44 ROMs not found')
class PreMidiFirmware(unittest.TestCase):
    """E44/F44: the tap inputs (row $FE of key columns $20-$27, PC keys 1-8 on the panel)."""

    def setUp(self):
        from peripherals.tap_inputs import TapInputs
        self.m = SDS6Machine()
        self.m.load_rom(E44, 0xE000)
        self.m.load_rom(F44, 0xF000)
        self.m.bus.ram[0x200:0x204] = bytes([0xA5, 0x00, 0x58, 0x04])
        self.m.reset()
        self.m.run_cycles(1500 * MS)
        self.taps = TapInputs(self.m.panel)
        self.strobes = []                                          # (S/H line, DAC at the strobe)
        write_sh = self.m.panel.write_sh
        self.m.panel.write_sh = lambda line, dac: (self.strobes.append((line, dac)), write_sh(line, dac))

    def test_tap_stopped_plays_voice(self):
        self.taps.tap(4)
        self.m.run_cycles(300 * MS)
        # SH_ClearAllThenSet: DAC 0 into S/H 0-7, DAC $B0 into voice 4 (S/H 3), then S/H 8 and 9
        self.assertEqual(self.strobes[:11], [(i, 0) for i in range(8)] + [(3, 0xB0), (8, 0xB0), (9, 0xB0)])
        self.assertFalse(any(self.m.bus.ram[0x40:0x60]))           # nothing recorded
        self.assertEqual(self.m.bus.ram[0x06], 0)                  # still stopped

    def test_tap_running_records_voice(self):
        self.m.panel.press(*keymap.matrix_key(0, 8))               # edit at switch-on: runs
        self.m.run_cycles(400 * MS)
        before = bytes(self.m.bus.ram[0x40:0x60])
        self.taps.tap(2)                                           # voice 2 = bit 6
        self.m.run_cycles(300 * MS)
        after = self.m.bus.ram[0x40:0x60]
        changed = [(i, before[i] ^ after[i]) for i in range(32) if before[i] != after[i]]
        self.assertEqual(len(changed), 1, changed)
        self.assertEqual(changed[0][1], 0x40)
        self.assertIn((1, 0xB0), self.strobes)                     # and it was played

    def test_voice_hits(self):
        """--voices: a tap sounds only its voice; pattern hits sound their voices every pass."""
        hits = []
        self.m.panel.on_voice = lambda line, level: level and line < 8 and hits.append((line, level))
        self.taps.tap(4)
        self.m.run_cycles(300 * MS)
        self.assertEqual(hits, [(3, 0xB0)])                         # not S/H 7 (DAC set 110 us late)
        hits.clear()
        self.m.panel.press(*keymap.matrix_key(0, 1))               # bass on step 1 (sequencer runs)
        self.m.run_cycles(300 * MS)
        self.m.panel.press(*keymap.matrix_key(8, 2))               # snare on step 9
        self.m.run_cycles(6000 * MS)                               # > one 32-step pass
        self.assertEqual({line for line, _ in hits}, {0, 1})
        self.assertTrue(all(level == 0x50 for _, level in hits))   # default hit level


class VoiceHitsE52(unittest.TestCase):
    def test_voice_hits(self):
        m = SDS6Machine()
        m.load_rom(E52, 0xE000)
        m.load_rom(F54, 0xF000)
        m.bus.ram[0x200:0x204] = bytes([0xA5, 0x00, 0x58, 0x04])
        m.reset()
        m.run_cycles(1500 * MS)
        hits = []
        m.panel.on_voice = lambda line, level: level and line < 8 and hits.append(line)
        m.panel.press(*keymap.matrix_key(0, 1))
        m.run_cycles(300 * MS)
        m.panel.press(*keymap.matrix_key(8, 2))
        m.run_cycles(6000 * MS)
        self.assertEqual(set(hits), {0, 1})
        self.assertGreaterEqual(hits.count(1), 1)


E52_MIDI, F54_MIDI = os.path.join(ROOT, 'E52_midi.bin'), os.path.join(ROOT, 'F54_midi.bin')


@unittest.skipUnless(os.path.exists(E52_MIDI), 'MIDIEXT ROMs not found')
class MidiExtFirmware(unittest.TestCase):
    def test_note_on_per_hit(self):
        out = bytearray()
        m = SDS6Machine(uart_output=out.append)
        m.load_rom(E52_MIDI, 0xE000)
        m.load_rom(F54_MIDI, 0xF000)
        m.reset()
        m.run_cycles(1500 * MS)
        press(m, 'ENTER')                                         # MIDI mode screen
        press(m, '0')                                             # MidiMode = 1 (on)
        self.assertEqual(m.bus.ram[0x201], 1)
        m.panel.press(*keymap.matrix_key(0, 1))                   # bass, step 1
        m.run_cycles(300 * MS)
        m.panel.press(*keymap.matrix_key(8, 2))                   # snare, step 9
        m.run_cycles(6000 * MS)                                   # > one 32-step pass
        # one note-on per hit on channel 10, velocity = level / 2; the note numbers come from
        # the ROM's note map (DIP SW1-1 off = SDS9 map), so only check that the two hits
        # give two different notes
        notes = {out[i + 1] for i in range(len(out) - 2) if out[i] == 0x99 and out[i + 2] == 0x28}
        self.assertEqual(len(notes), 2, notes)


E52_CART, F54_CART = os.path.join(ROOT, 'E52_cart.bin'), os.path.join(ROOT, 'F54_cart.bin')


@unittest.skipUnless(os.path.exists(E52_CART), 'CART ROMs not found')
class MidiCartridgeBoard(unittest.TestCase):
    """CART build: 6850 on a board in the cartridge slot ($2000), found by a presence check.
    The same ROM must run on Rev1 and Rev2 main boards, with the MIDI board, a memory pack or
    an empty slot - MIDI only when the board is there, never a hang."""

    def machine(self, board, slot):
        out = bytearray()
        m = SDS6Machine(uart_output=out.append, board=board, slot=slot, midi_expansion=False)
        m.load_rom(E52_CART, 0xE000)
        m.load_rom(F54_CART, 0xF000)
        m.reset()
        m.run_cycles(1500 * MS)
        return m, out

    def play(self, m):
        """MIDI on, two hits, run 3 s: return the distinct scan line positions seen."""
        press(m, 'ENTER')
        press(m, '0')
        m.panel.press(*keymap.matrix_key(0, 1))
        m.run_cycles(300 * MS)
        m.panel.press(*keymap.matrix_key(8, 2))
        seen = set()
        for _ in range(300):                 # every 10 ms: the scan line is lit only part of the
            m.run_cycles(10 * MS)            # time, so coarse samples depend on the IRQ/NMI phase
            seen.update(c for c, v in enumerate(m.panel.matrix_columns()) if v == 0xFF)
        return seen

    def notes(self, out):
        return {out[i + 1] for i in range(len(out) - 2) if out[i] == 0x99}

    def test_midi_board_on_rev2_and_rev1(self):
        for board in ('rev2', 'rev1'):
            m, out = self.machine(board, 'midi')
            self.assertFalse(m.bus.ram[0xF9] & 0x80, f'{board}: ACIA not found')
            seen = self.play(m)
            self.assertGreater(len(seen), 5, f'{board}: sequencer not running')
            self.assertEqual(len(self.notes(out)), 2, f'{board}: note-ons {self.notes(out)}')

    def test_memory_pack_no_midi_no_hang_no_corruption(self):
        for board in ('rev2', 'rev1'):
            m, out = self.machine(board, 'pack')
            m.bus.cart[0x1000:0x1002] = b'\x11\x22'          # cartridge $3000 (= $7000 on Rev1)
            self.assertTrue(m.bus.ram[0xF9] & 0x80, f'{board}: memory pack taken for an ACIA')
            seen = self.play(m)
            self.assertGreater(len(seen), 5, f'{board}: sequencer not running (hang?)')
            self.assertEqual(out, bytearray(), f'{board}: MIDI output without an ACIA')
            self.assertEqual(bytes(m.bus.cart[0x1000:0x1002]), b'\x11\x22', f'{board}: cartridge corrupted')
            self.assertEqual(m.bus.cart[0], 0x00, f'{board}: probe byte at $2000 not cleared')

    def test_memory_pack_dump_still_works(self):
        m, _ = self.machine('rev2', 'pack')
        m.panel.press(*keymap.matrix_key(0, 1))
        m.run_cycles(300 * MS)
        for k in ('STORE', 'PATTERN', '0', '1', 'ENTER', 'ABORT', 'DUMP', 'PATTERN', 'SEQ', 'SONG'):
            press(m, k, 500)
        m.run_cycles(4000 * MS)
        self.assertEqual(bytes(m.bus.cart[0x201:0x2000]), bytes(m.bus.ram[0x201:0x2000]))
        self.assertEqual(m.bus.cart[0x200], 0xA5)                # $2200 marker

    def test_empty_slot(self):
        m, out = self.machine('rev1', 'empty')
        self.assertTrue(m.bus.ram[0xF9] & 0x80)
        self.assertGreater(len(self.play(m)), 5)
        self.assertEqual(out, bytearray())


# SDS6MON matrix numbers: 3 x 5 font in rows 2-6, 4 columns per character (tests.s MatFont)
MAT_FONT = {(0x7C, 0x44, 0x7C): '0', (0x24, 0x7C, 0x04): '1', (0x5C, 0x54, 0x74): '2',
            (0x44, 0x54, 0x7C): '3', (0x70, 0x10, 0x7C): '4', (0x74, 0x54, 0x5C): '5',
            (0x7C, 0x54, 0x5C): '6', (0x40, 0x40, 0x7C): '7', (0x7C, 0x54, 0x7C): '8',
            (0x74, 0x54, 0x7C): '9', (0x3C, 0x50, 0x3C): 'A', (0x7C, 0x54, 0x28): 'B',
            (0x38, 0x44, 0x44): 'C', (0x7C, 0x44, 0x38): 'D', (0x7C, 0x54, 0x44): 'E',
            (0x7C, 0x50, 0x40): 'F', (0, 0, 0): ' ', (0x10, 0x10, 0x10): '-'}


def matrix_text(m):
    """The 8 characters drawn on the matrix ('?' = not a font character). Bit 0 (the
    prompt marker in column 1) and bit 7 are outside the font."""
    cols = [c & 0x7E for c in m.panel.matrix_columns()]
    return ''.join(MAT_FONT.get(tuple(cols[i:i + 3]), '?') if not cols[i + 3] else '?'
                   for i in range(0, 32, 4))


@unittest.skipUnless(os.path.exists(SDS6MON), 'SDS6MON image not found')
class TestMonitor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = bytearray()
        m = cls.m = SDS6Machine(uart_output=terminal_into(cls.out))
        with open(SDS6MON, 'rb') as f:
            m.load_rom(f.read()[0xE000:], 0xE000)
        m.reset()
        for _ in range(600):                                       # power-up RAM test (~34 s)
            m.run_cycles(100 * MS)
            if cls.out.endswith(b'> '):
                break
        m.run_cycles(200 * MS)

    def type(self, text, ms):
        n = len(self.out)
        for ch in text:
            self.m.acia.provide_input(ch)
            self.m.run_cycles(30 * MS)
        self.m.run_cycles(ms * MS)
        return self.out[n:].decode('latin-1')

    def test_1_banner(self):
        self.assertIn('SDS6MON', self.out.decode('latin-1'))

    def test_2_display_rows(self):
        self.type('N01', 150)
        cols = self.m.panel.matrix_columns()
        self.type('\x1b', 300)
        self.assertEqual(cols, [0x80] * 32)                        # first step: top row

    def test_2b_columns(self):
        """N 02: columns in order, ~80 ms each, never two lines for longer than the ~0.5 ms
        the ROM takes to write them."""
        self.type('N02', 0)
        steps, double, ms = [], 0, 0
        for ms in range(3000):
            self.m.run_cycles(MS)
            lit = [c for c, v in enumerate(self.m.panel.matrix_columns(persist=True)) if v]
            double += len(lit) > 1
            if len(lit) == 1 and (not steps or steps[-1][0] != lit[0]):
                steps.append((lit[0], ms))
        self.type('\x1b', 300)
        self.assertGreater(len(steps), 30)
        for (a, t), (b, t2) in zip(steps[1:], steps[2:]):
            self.assertEqual(b, (a + 1) % 32)
            self.assertTrue(65 <= t2 - t <= 95, t2 - t)
        self.assertLess(double, 5)

    def test_2a_rows_change_cleanly(self):
        """Each rows-test step reaches every column at once (DisplayFlush), and the panel's
        blink bridging does not show two rows in one column: no mixed frame lasts > 2 ms."""
        self.type('N01', 0)
        clean = {bytes([1 << b] * 32) for b in range(8)} | {bytes([0xFF] * 32), bytes(32)}
        run = worst = 0
        for _ in range(3000):                                       # > one full pass
            self.m.run_cycles(1 * MS)
            if bytes(self.m.panel.matrix_columns(persist=True)) in clean:
                run = 0
            else:
                run += 1
                worst = max(worst, run)
        self.type('\x1b', 300)
        self.assertLessEqual(worst, 2)      # the flush shares the CPU with a ~230-cycle IRQ

    def test_3_switches(self):
        self.type('N05', 300)
        n = len(self.out)
        press(self.m, '3')
        self.type('\x1b', 300)
        out = self.out[n:].decode('latin-1')
        self.assertIn('Key 25 row 03 down', out)
        self.assertIn('Key 25 row 03 up', out)

    def test_4_cartridge(self):
        out = self.type('N07', 9000)
        self.assertIn('Chip select: OK', out)
        self.assertEqual(self.m.panel.led_register(5), 0x67)       # "P"
        self.assertEqual(sds6_to_panel(0x67), 0b1110011)           # segments a b e f g
        self.assertEqual(matrix_text(self.m), '00000000')          # 0 errors in blocks 0-3

    def test_5_timing_on_matrix(self):
        out = self.type('N10', 1500)
        irq = re.search(r'IRQ: (\d+) per second', out).group(1)
        self.assertEqual(matrix_text(self.m), irq.rjust(4) + ' 100')

    def test_6_checksums_on_matrix(self):
        out = self.type('N11', 1500)
        sums = re.findall(r'U2[01] \$\w{4}-\$\w{4}: \$([0-9A-F]{4})', out)
        self.assertEqual(len(sums), 2)
        self.assertEqual(matrix_text(self.m), sums[0] + sums[1])

    def test_7_next_test_clears_matrix(self):
        self.type('N11', 1500)
        self.type('N06', 300)                                      # ADC: digits only
        self.type('\x1b', 300)
        self.assertEqual(matrix_text(self.m), ' ' * 8)


class FaultBus(SDS6Bus):
    """SDS6Bus with stuck RAM bits (address -> (and_mask, or_mask), applied on read) and a count
    of writes that reach the VIA through a mirror address (anything but $8080-$808F)."""

    def __getitem__(self, a):
        v = SDS6Bus.__getitem__(self, a)
        f = self.faults.get(a)
        return (v & f[0]) | f[1] if f else v

    def __setitem__(self, a, v):
        if a >= 0x8000 and self._is_via(a) and (a & 0xFFF0) != 0x8080:
            self.via_mirror_writes += 1
        SDS6Bus.__setitem__(self, a, v)


SEG_DIGITS = {0x7E: '0', 0x30: '1', 0x6D: '2', 0x79: '3', 0x33: '4', 0x5B: '5', 0x5F: '6', 0x70: '7',
              0x7F: '8', 0x73: '9', 0x77: 'A', 0x1F: 'B', 0x4E: 'C', 0x3D: 'D', 0x4F: 'E', 0x47: 'F',
              0x67: 'P', 0x00: ' '}


@unittest.skipUnless(os.path.exists(SDS6MON), 'SDS6MON image not found')
class MonitorPowerUp(unittest.TestCase):
    """SDS6MON power-up RAM test ($0000-$1FFF): page count on the digits, pass / fail display,
    terminal report, VIA left as set up, N 0C retention result. See the SDS6MON README."""

    def boot(self, faults=None, ram=None, limit_ms=40_000):
        self.out = bytearray()
        m = self.m = SDS6Machine(uart_output=terminal_into(self.out))
        m.bus.__class__ = FaultBus
        m.bus.faults, m.bus.via_mirror_writes = dict(faults or {}), 0
        with open(SDS6MON, 'rb') as f:
            m.load_rom(f.read()[0xE000:], 0xE000)
        if ram:
            ram(m.bus.ram)
        m.reset()
        self.timeline, ms = [], 0                   # (ms, digits) on every change
        while ms < limit_ms:
            m.run_cycles(100 * MS)
            ms += 100
            d = self.digits()
            if not self.timeline or self.timeline[-1][1] != d:
                self.timeline.append((ms, d))
            if self.out.endswith(b'> ') or self.fail_display():
                break
        self.ms = ms
        return m

    def digits(self):
        """The two digits as text; a lit decimal point is shown as '.' after the digit. The right
        point alone is the SDS6MON keypad entry cursor and is left out."""
        left, right = self.m.panel.led_register(5), self.m.panel.led_register(6)
        if right & 0x80 and not left & 0x80:
            right &= 0x7F
        return ''.join(SEG_DIGITS.get(v & 0x7F, '?') + ('.' if v & 0x80 else '') for v in (left, right))

    def fail_display(self):
        return all(c == 0xFF for c in self.m.panel.matrix_columns()) and '.' in self.digits()

    def text(self):
        return self.out.decode('latin-1')

    def assert_halted(self, page, digits):
        m = self.m
        self.assertTrue(self.fail_display(), (self.digits(), m.panel.matrix_columns()))
        self.assertEqual(self.digits(), digits)
        self.assertEqual([m.panel.led_register(j) for j in (0, 1, 2, 3, 4, 7)], [0] * 6)  # LEDs off
        self.assertEqual(m.via.reg[m.via.ORB], page)                   # failing page on PB0-PB6
        pc = m.mpu.pc
        m.run_cycles(500 * MS)
        self.assertEqual(m.mpu.pc, pc)                                 # halted in a JMP * loop
        self.assertEqual(self.digits(), digits)                        # held (interrupts off)

    @staticmethod
    def retention_pattern(damage=0):
        """RAM as N 0C leaves it: 'RET6' + ((low XOR high) + $5A) at $1000-$1FFF."""
        def fill(ram):
            for a in range(0x1000, 0x2000):
                ram[a] = (((a & 0xFF) ^ (a >> 8)) + 0x5A) & 0xFF
            ram[0x1000:0x1004] = b'RET6'
            for i in range(damage):
                ram[0x1800 + i] ^= 0xFF
        return fill

    def test_clean_power_up(self):
        m = self.boot()
        self.assertTrue(self.out.endswith(b'> '), self.text()[-200:])
        self.assertLess(self.ms, 40_000)        # ~34 s at 1 MHz (the IRQ handler takes ~57 %)
        shown = [d for _, d in self.timeline]
        pages = ['%02X' % p for p in range(0x02, 0x20)]
        self.assertEqual([d for d in shown if d in pages], pages)     # every page 02..1F, in order
        self.assertEqual(shown[-1], 'PA')
        self.assertIn('SDS6MON', self.text())
        self.assertNotIn('RAM retention', self.text())                 # no N 0C pattern: no report
        self.assertNotIn('FAILED', self.text())
        cols = [m.panel.matrix_columns()]
        for _ in range(20):                                            # 20 x 5 ms: steady, no
            m.run_cycles(5 * MS)                                       # flashing cursor line
            cols.append(m.panel.matrix_columns())
        for c in cols:
            self.assertEqual(c, [0] * 32)                              # matrix dark
        m.run_cycles(100 * MS)
        self.assertEqual(self.digits(), 'PA')
        self.assertTrue(m.panel.led_register(6) & 0x80)                # "PA." entry cursor: ready
        # the display scan never wrote past the display into the VIA mirrors: setup_via kept
        self.assertEqual(m.bus.via_mirror_writes, 0)
        self.assertEqual((m.via.reg[m.via.DDRA], m.via.reg[m.via.DDRB], m.via.reg[m.via.ACR]),
                         (0xFF, 0x7F, 0x00))
        out = self.type_after_boot('N06', 300)                         # ADC after boot
        self.assertIn('ADC $9C', out)

    def type_after_boot(self, text, ms):
        self.m.via.tempo_pot = 0x9C
        n = len(self.out)
        for ch in text:
            self.m.acia.provide_input(ch)
            self.m.run_cycles(30 * MS)
        self.m.run_cycles(ms * MS)
        self.m.acia.provide_input('\x1b')
        self.m.run_cycles(200 * MS)
        return self.out[n:].decode('latin-1')

    def test_retention_pass(self):
        self.boot(ram=self.retention_pattern())
        self.assertIn('RAM retention: PASS', self.text())
        self.assertTrue(self.out.endswith(b'> '))

    def test_retention_fail(self):
        self.boot(ram=self.retention_pattern(damage=3))
        self.assertIn('RAM retention: FAIL, 3 bytes changed', self.text())
        self.assertTrue(self.out.endswith(b'> '))
        self.m.run_cycles(30 * MS)                  # the IRQ copies the display out (6.4 ms)
        self.assertEqual(matrix_text(self.m), '   3    ')

    def test_fault_main_ram(self):
        self.boot(faults={0x0A37: (0xF7, 0x00)})                       # bit 3 stuck at 0
        self.assert_halted(0x0A, '0.A.')
        self.assertIn('RAM test FAILED, page $0A', self.text())
        self.assertIn('Error: 01 Addr: 0A37 Exp: FF Read: F7', self.text())
        self.assertNotIn('SDS6MON', self.text())

    def test_fault_stack_page(self):
        self.boot(faults={0x0150: (0xFF, 0x01)})                       # bit 0 stuck at 1
        self.assert_halted(0x01, '0.1.')
        self.assertEqual(self.out, bytearray())                        # ACIA not set up yet

    def test_fault_zero_page(self):
        self.boot(faults={0x0080: (0xFF, 0x40)})                       # bit 6 stuck at 1
        self.assert_halted(0x00, '0.0.')
        self.assertEqual(self.out, bytearray())


@unittest.skipUnless(os.path.exists(SDS6MON), 'SDS6MON image not found')
class MonitorKeypad(unittest.TestCase):
    """SDS6MON from the panel: keypad digits + ENTER run a numbered test (decimal numbers),
    ABORT stops it, and no key counts until every key has read up."""

    @staticmethod
    def boot(hold=None):
        out = bytearray()
        m = SDS6Machine(uart_output=terminal_into(out))
        with open(SDS6MON, 'rb') as f:
            m.load_rom(f.read()[0xE000:], 0xE000)
        m.reset()
        if hold:
            m.panel.press(*hold, hold_cycles=10 ** 9)            # held from power-up on
        for _ in range(400):
            m.run_cycles(100 * MS)
            if out.endswith(b'> '):
                break
        return m, out

    @classmethod
    def setUpClass(cls):
        cls.m, cls.out = cls.boot()

    def keys(self, *names, ms=300):
        n = len(self.out)
        for k in names:
            press(self.m, k, ms)
        return self.out[n:].decode('latin-1')

    def term(self, text, ms):
        n = len(self.out)
        for ch in text:
            self.m.acia.provide_input(ch)
            self.m.run_cycles(30 * MS)
        self.m.run_cycles(ms * MS)
        return self.out[n:].decode('latin-1')

    def digits(self):
        return self.m.panel.led_register(5), self.m.panel.led_register(6)

    def test_1_keypad_runs_test(self):
        self.keys('0', '1')
        self.assertEqual(self.digits(), (0x7E, 0xB0))               # "01." while typing (cursor)
        n = len(self.out)
        press(self.m, 'ENTER', 100)
        seen = []
        for _ in range(8):                                          # rows test, first step
            self.m.run_cycles(50 * MS)
            seen.append(self.m.panel.matrix_columns())
        self.assertIn('N 01', self.out[n:].decode('latin-1'))
        self.assertIn([0x80] * 32, seen)

    def test_2_abort_stops_test(self):
        self.keys('ABORT', ms=400)
        self.assertTrue(self.out.endswith(b'> '), self.out[-80:])
        self.assertEqual(self.m.panel.matrix_columns(), [0] * 32)   # cleared
        self.assertEqual(self.digits(), (0, 0x80))                  # entry cursor: ready

    def test_3_abort_clears_entry_then_adc(self):
        self.m.via.tempo_pot = 0x9C
        self.keys('9', 'ABORT')
        self.assertEqual(self.digits(), (0, 0x80))                  # entry cleared, cursor kept
        out = self.keys('0', '6', 'ENTER', ms=400)
        self.assertIn('N 06', out)
        self.assertIn('ADC $9C', out)
        self.keys('ABORT', ms=400)
        self.assertTrue(self.out.endswith(b'> '))

    def test_4_abort_is_a_key_in_the_switch_test(self):
        self.keys('0', '5', 'ENTER')
        out = self.keys('ABORT')
        self.assertIn('Key 24 row 04 down', out)                    # reported, not a stop
        self.assertFalse(self.out.endswith(b'> '))
        self.term('\x1b', 300)
        self.assertTrue(self.out.endswith(b'> '))

    def test_5_decimal_test_numbers(self):
        self.assertIn('No such test', self.term('N1A', 300))       # hex digit: not a number
        self.assertIn('No such test', self.term('N25', 300))       # past the last test (24)
        self.assertIn('Measuring IRQ and NMI', self.term('N10', 2500))
        self.assertIn('Retention pattern written', self.term('N12', 1500))

    def test_stuck_key_blocks_keypad(self):
        m, out = self.boot(hold=keymap.matrix_key(10, 3))          # column $0A, row $DF
        m.run_cycles(1500 * MS)
        self.assertIn('Key held: column $0A rows $DF', out.decode('latin-1'))
        n = len(out)
        for k in ('0', '1', 'ENTER'):
            press(m, k, 300)
        self.assertNotIn('N 01', out[n:].decode('latin-1'))         # ignored while held
        for k in m.panel._keys:                                     # release it
            k[1] = min(k[1], m.mpu.processorCycles)
        m.run_cycles(200 * MS)
        self.assertIn('Keypad ready', out.decode('latin-1'))
        n = len(out)
        for k in ('0', '1', 'ENTER'):
            press(m, k, 300)
        self.assertIn('N 01', out[n:].decode('latin-1'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
