"""SDS6 address decode (main PCB U2/U3 74155 + expansion PCB), confirmed memory map.

  $0000-$1FFF  RAM, 4 x 6116, battery backed (user data at $0200-$1FFF)
  $2000-$3FFF  cartridge RAM, 4 x 2K on expansion socket P13 (blocks can be absent)
  $4000-$7FFF  expansion (Rev2): 6850 ACIA at $7000 (control/status) / $7001 (data)
  $8000-$8FFF  ~DISPLAY: panel I/O (mirror $C000-$CFFF, A14 not decoded by U2)
               VIA 6522 at $8080-$808F: CS1 = NOR(A4, A11, A14), ~CS2 = NAND(A15, A7)
               ANAL_ENABLE (S/H strobes) $8090-$809F: ~DISPLAY & A7 & A4
  $9000-$9FFF  RESET_COUNTERS read (DIP / SYNC), mirror $D000-$DFFF
  $A000-$BFFF  EPROM mirror;  $A400-$A403 are written once at reset (expansion device)
  $E000-$EFFF  EPROM U20,  $F000-$FFFF EPROM U21 (vectors)
Reading a missing cartridge block returns the high address byte (floating bus).

Hardware options (to try one ROM on different units):
  board           'rev2' (default, MIDI main board) or 'rev1': $4000-$7FFF is a mirror of
                  $0000-$3FFF (RAM + cartridge) - per the main schematic's link note
  slot            what is in the cartridge slot: 'pack' (memory pack, 4 x 2K RAM, default),
                  'midi' (a 6850 board decoded at $2000-$21FF only: ~OFF_RAM_20, A9=A10=0) or
                  'empty'
  midi_expansion  Rev2: the MIDI expansion PCB's 6850 at $7000/$7001 is fitted (default True)
Unconnected addresses read the high address byte (the 6502's floating bus).
"""


class SDS6Bus:
    def __init__(self, panel, via, acia, board='rev2', slot='pack', midi_expansion=True):
        if board not in ('rev1', 'rev2') or slot not in ('pack', 'midi', 'empty'):
            raise ValueError(f'bad hardware option board={board!r} slot={slot!r}')
        self.board, self.slot = board, slot
        self.expansion_acia = midi_expansion and board == 'rev2'
        self.ram = bytearray(0x2000)
        self.cart = bytearray(0x2000)
        self.cart_present = [slot == 'pack'] * 4
        self.rom = bytearray([0xFF] * 0x2000)
        self.panel = panel
        self.via = via
        self.acia = acia
        self.expansion_writes = {}          # unmodelled expansion registers ($A4xx etc.)

    @staticmethod
    def _is_via(a):
        return (a & 0xC000) == 0x8000 and not (a & 0x0800) and (a & 0x80) and not (a & 0x10)

    def __getitem__(self, a):
        if a >= 0xE000:
            return self.rom[a - 0xE000]
        if a < 0x2000:
            return self.ram[a]
        if a < 0x4000:
            if self.slot == 'midi':
                return self.acia.read(a & 1) if a < 0x2200 else a >> 8
            block = (a - 0x2000) >> 11
            return self.cart[a - 0x2000] if self.cart_present[block] else a >> 8
        if a < 0x8000:
            if self.board == 'rev1':
                return self[a - 0x4000]             # Rev1: mirror of $0000-$3FFF
            if self.expansion_acia and (a & 0xFFFE) == 0x7000:
                return self.acia.read(a & 1)
            return a >> 8
        if self._is_via(a):
            return self.via.read(a & 0x0F)
        sel = (a >> 12) & 0x03                  # A13:A12 (U2)
        if sel == 0:                            # ~DISPLAY: key rows
            if not (a & 0x80):
                return self.panel.read_rows(a & 0x0C)
            return 0xFF
        if sel == 1:                            # RESET_COUNTERS
            return self.panel.dip_sync
        return self.rom[a & 0x1FFF]             # $A000-$BFFF mirror

    def __setitem__(self, a, v):
        v &= 0xFF
        if a < 0x2000:
            self.ram[a] = v
            return
        if a < 0x4000:
            if self.slot == 'midi':
                if a < 0x2200:
                    self.acia.write(a & 1, v)
                return
            block = (a - 0x2000) >> 11
            if self.cart_present[block]:
                self.cart[a - 0x2000] = v
            return
        if a < 0x8000:
            if self.board == 'rev1':
                self[a - 0x4000] = v                # Rev1: mirror of $0000-$3FFF
                return
            if self.expansion_acia and (a & 0xFFFE) == 0x7000:
                self.acia.write(a & 1, v)
            return
        if a >= 0xE000:
            return
        if self._is_via(a):
            self.via.write(a & 0x0F, v)         # (the display decode is selected as well)
        sel = (a >> 12) & 0x03
        if sel == 0:
            low = a & 0xFF
            if low & 0x80:
                if low & 0x10:                  # ANAL_ENABLE
                    self.panel.write_sh(low & 0x0F, self.via.dac)
            elif low < 0x40:
                self.panel.write_display(low, v)
        elif sel == 2 and (a & 0xFF00) == 0xA400:
            self.expansion_writes[a] = v        # factory reset writes $A400-$A403 (unknown device)

    def load_rom(self, data, address):
        if not (0xE000 <= address and address + len(data) <= 0x10000):
            raise ValueError('ROMs live at $E000-$FFFF')
        self.rom[address - 0xE000:address - 0xE000 + len(data)] = data
