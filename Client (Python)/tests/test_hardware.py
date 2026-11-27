"""Headless hardware tests: the factory firmware and the SDS6MON test monitor on SDS6Machine.

  .venv\\Scripts\\python -m unittest discover -s tests -v

SDS6MON tests need the monitor image; set SDS6MON_BIN or keep the default SVN build path.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sds6_machine import SDS6Machine                      # noqa: E402
from peripherals import keymap                            # noqa: E402
from peripherals.seven_segment import sds6_to_panel       # noqa: E402

ROOT = os.path.dirname(HERE)
E52, F54 = os.path.join(ROOT, 'E52.bin'), os.path.join(ROOT, 'F54.bin')
SDS6MON = os.environ.get('SDS6MON_BIN',
                         r'C:\Projects\Sandboxes\SVN\Simmons_SDS6\trunk\Test\SDS6MON\Project\SDS6MON.bin')
MS = 1000


def press(m, name, ms=150):
    code = keymap.FUNCTION_KEYS.get(name) or keymap.DIGITS.get(name)
    m.panel.press(code[0], code[1])
    m.run_cycles(ms * MS)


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
        press(self.m, 'PLAY')                                      # $20/$7F -> E800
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
        for key in ('PLAY', 'SHOW', 'CLEAR'):              # the pressed key turns red
            press(self.m, 'ABORT')
            press(self.m, key)
            self.assertIn(key, lit(kb.red_leds), key)
        press(self.m, 'ABORT')
        press(self.m, 'PLAY')                              # PLAY offers PATTERN SEQ SONG (+ ABORT)
        self.assertTrue({'PATTERN', 'SEQ', 'SONG', 'ABORT'} <= lit(kb.green_leds))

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


@unittest.skipUnless(os.path.exists(SDS6MON), 'SDS6MON image not found')
class TestMonitor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = bytearray()
        m = cls.m = SDS6Machine(uart_output=cls.out.append)
        with open(SDS6MON, 'rb') as f:
            m.load_rom(f.read()[0xE000:], 0xE000)
        m.reset()
        m.run_cycles(30_000 * MS)                                  # power-up RAM test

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
