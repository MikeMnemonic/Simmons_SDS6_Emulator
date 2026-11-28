"""Build a demonstration drum piece for the SDS6 MIDIEXT firmware as a SysEx dump.

  python demo/make_demo.py [out.syx]        default: demo/sds6_demo.syx (+ sds6_demo.bin)

The image is the user data RAM $0200-$1FFF in the format of SDS6_userdata_format.md
(patterns, sequences, songs). Load it with:  python dap_client.py loadsyx demo/sds6_demo.syx
then answer the 0 / 1 / 2 prompts with PATTERN, SEQ, SONG (as for a cartridge load) and press
RESET after "AC". Verified against the MIDIEXT firmware: the loaded RAM equals sds6_demo.bin.

Channels as on the General MIDI note map (ENTER 2), which the image also selects ($0201 = 2):
  1 kick  2 snare  3 side stick  4 hi tom  5 mid tom  6 low tom  7 closed hat  8 open hat
32 steps per pattern, quarter notes on steps 1, 9, 17, 25 (16ths on the odd steps).

Contents:
  Pattern 01 Groove A        kick / snare backbeat, 8th hats
  Pattern 02 Groove B        syncopated kick, 16th hats, ghost snares, open hat
  Pattern 03 Tom fill        groove for two beats, then a snare / tom run down
  Pattern 04 Crash ending    one big hit
  Pattern 05 Intro           side stick and hats
  Sequence 01 Verse          05 05 01 01 01 02 01 03
  Sequence 02 Chorus         02 02 02 03 02 02 03 04
  Song 01                    sequences 01 02
"""
import os
import sys

BASE, END = 0x0200, 0x2000
RECORDS = 0x0458
KICK, SNARE, STICK, TOM_HI, TOM_MID, TOM_LO, HAT, OPEN_HAT = range(1, 9)
TEMPO = 0x49     # VIA timer T: step = T*256*4 us = 75 ms; tempo display 111 - T/2 = 75


def pattern(length, hits):
    """hits: {step (1..32): {channel (1..8): dynamics 1..9 or None = default 6}}"""
    steps = [0] * length
    dyn = []
    for step, chans in sorted(hits.items()):
        for ch, value in sorted(chans.items()):
            steps[step - 1] |= 0x80 >> (ch - 1)              # bit 7 = channel 1
            if value is not None and value != 6:
                dyn += [0x80 | (step - 1), (ch - 1) << 4 | value]
    used = [i for i, s in enumerate(steps) if s]
    if len(used) > 15:                                      # dense, as the firmware stores it
        rec = [length - 1] + steps
    else:                                                   # sparse
        rec = [0x20 | (length - 1)]
        for i in used:
            rec += [0xC0 | i, steps[i]]
    return bytes(rec + dyn + [0])


def add(hits, step, ch, value=None):
    hits.setdefault(step, {})[ch] = value


def groove_a():
    h = {}
    for s in range(1, 33, 4):
        add(h, s, HAT, 7 if s % 8 == 1 else 4)
    for s in (1, 17, 21):
        add(h, s, KICK, 8 if s != 21 else 6)
    for s in (9, 25):
        add(h, s, SNARE, 8)
    return pattern(32, h)


def groove_b():
    h = {}
    for s in range(1, 33, 2):
        if s == 29:
            add(h, s, OPEN_HAT, 7)
        elif s != 31:
            add(h, s, HAT, 7 if s % 8 == 1 else 5 if s % 4 == 1 else 3)
    for s, v in ((1, 9), (7, 6), (17, 8), (23, 6), (27, 7)):
        add(h, s, KICK, v)
    for s, v in ((9, 8), (25, 9), (15, 2), (31, 2)):
        add(h, s, SNARE, v)
    return pattern(32, h)


def tom_fill():
    h = {}
    for s in (1, 5, 9, 13):
        add(h, s, HAT, 7 if s % 8 == 1 else 4)
    add(h, 1, KICK, 8)
    add(h, 9, SNARE, 8)
    run = [(17, SNARE, 5), (19, SNARE, 6), (21, TOM_HI, 6), (23, TOM_HI, 7),
           (25, TOM_MID, 7), (27, TOM_MID, 8), (29, TOM_LO, 8), (31, TOM_LO, 9)]
    for s, ch, v in run:
        add(h, s, ch, v)
    add(h, 17, KICK, 7)
    add(h, 31, KICK, 9)
    return pattern(32, h)


def crash_ending():
    h = {}
    for ch in (KICK, OPEN_HAT, TOM_LO):
        add(h, 1, ch, 9)
    return pattern(32, h)


def intro():
    h = {}
    for s in range(1, 33, 4):
        add(h, s, HAT, 6 if s % 8 == 1 else 3)
    for s in (1, 17):
        add(h, s, KICK, 7)
    for s in (9, 25):
        add(h, s, STICK, 7)
    return pattern(32, h)


def bcd(n):
    return (n // 10) << 4 | n % 10


def item_list(tempo, items):
    return bytes([(tempo - 0x80) & 0xFF, 0] + [bcd(i) for i in items] + [0])


def build():
    patterns = {1: groove_a(), 2: groove_b(), 3: tom_fill(), 4: crash_ending(), 5: intro()}
    sequences = {1: item_list(TEMPO, [5, 5, 1, 1, 1, 2, 1, 3]),
                 2: item_list(TEMPO, [2, 2, 2, 3, 2, 2, 3, 4])}
    songs = {1: item_list(TEMPO, [1, 2])}

    ram = bytearray(END - BASE)

    def poke16(addr, value):
        ram[addr - BASE] = value & 0xFF
        ram[addr - BASE + 1] = value >> 8

    ptr = RECORDS
    for table, records in ((0x0202, patterns), (0x02C8, sequences), (0x038E, songs)):
        for num, rec in records.items():
            poke16(table + 2 * num, ptr)
            ram[ptr - BASE:ptr - BASE + len(rec)] = rec
            ptr += len(rec)
    assert ptr < END
    ram[0] = 0xA5          # data valid
    ram[1] = 2             # MIDI on, General MIDI note map
    poke16(0x0202, ptr)    # end pointer
    return bytes(ram)


def encode_sysex(ram):
    nibs = bytearray()
    for b in ram:
        nibs += bytes([b >> 4, b & 15])
    return bytes([0xF0, 0x7D, 0x53, 0x02]) + bytes(nibs) + bytes([sum(nibs) & 0x7F, 0xF7])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'sds6_demo.syx')
    ram = build()
    with open(out, 'wb') as f:
        f.write(encode_sysex(ram))
    with open(os.path.splitext(out)[0] + '.bin', 'wb') as f:
        f.write(ram)
    used = ram[2] | ram[3] << 8
    print(f'{out}: {used - RECORDS} bytes of records, end ${used:04X}')


if __name__ == '__main__':
    main()
