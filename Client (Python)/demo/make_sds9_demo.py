"""Convert the factory auto-demonstration of the Simmons SDS9 into an SDS6 SysEx dump.

  python demo/make_sds9_demo.py <SDS9 ROM v6.6, 16 KB> [out.syx]    default: demo/sds9_demo.syx (+ .bin)

The demo data is read from the SDS9 ROM image (address $3010); the ROM itself is not part of this
project. Each part of the demo becomes one sequence with its own tempo, and song 01 plays them all.
Notes are rounded to the nearest step of the demo's own grid. Format: see make_demo.py.

SDS6 channels 1-6 = SDS9 voices bass, snare, rim, hi tom, mid tom, lo tom: the same order as the
first six notes of the General MIDI note map, which the image selects ($0201 = 2).
The SDS6 cannot store the kit changes and the echo of the SDS9.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_demo import BASE, END, RECORDS, encode_sysex, item_list, pattern      # noqa: E402

DEMO = 0x3010                        # demo data in the SDS9 ROM
# MIDI velocity sent by the SDS6 for dynamics 1..9 (DAC level / 2)
VELOCITY = dict(zip(range(1, 10), (12, 16, 20, 24, 32, 40, 56, 80, 127)))

# One sequence per part: name, SDS6 timer T (step = T x 1.024 ms, plus about 0.2 ms that the
# firmware needs; measured in the emulator), pattern lengths in steps, and
# the demo's own grid as (from ms, to ms, time of step 0 in ms, ms per step, number of step 0).
PARTS = (
    ('Intro, kit A1', 63, [32] * 6 + [10], [(3000, 15000, 3652, 64.78, 0)]),
    ('Triplets, kit B2', 87, [24] * 2, [(16600, 21000, 16705, 89.70, 0)]),
    ('Groove, kit B2', 64, [32] * 3 + [29], [(21000, 27000, 21012, 65.84, 0)]),
    ('Tom fill and main groove, kits A1 C5 B2 C5 D1', 59, [32] * 20,
     [(29000, 31100, 29224, 60.86, 0), (31100, 65600, 31176, 61.08, 32),
      (65600, 67000, 66120, 61.16, 32 + 17 * 32 + 28)]),
)


def read_demo(rom):
    """Returns the notes as (time in ms, voice 0-5, velocity)."""
    p, t, status, notes = DEMO, 0, 0, []
    while True:
        delta = rom[p]
        p += 1
        if delta & 0x80:                                    # long delta time: two bytes
            delta = 128 + 256 * (delta & 0x7F) + rom[p]
            p += 1
        t += 2 * delta                                      # 2 ms per tick
        if rom[p] == 0xFE:                                  # end: the SDS9 starts again
            return notes
        if rom[p] & 0x80:                                   # else running status
            status = rom[p]
            p += 1
        if status == 0x90:
            notes.append((t, rom[p] & 7, rom[p + 1]))
            p += 2
        else:                                               # kit change
            p += 1


def dynamics(velocity):
    """SDS6 dynamics value with the nearest level (as a ratio)."""
    return min(VELOCITY, key=lambda d: max(VELOCITY[d] / velocity, velocity / VELOCITY[d]))


def convert(notes):
    """Returns (patterns {number: record}, sequences [(T, [numbers])], largest shift in ms)."""
    patterns, sequences, used, shift = {}, [], 0, 0
    for _, timer, lengths, grids in PARTS:
        steps = {}                                          # step from 0 -> {channel: dynamics}
        for start, stop, origin, size, first in grids:
            for t, voice, velocity in notes:
                if start <= t < stop:
                    k = round((t - origin) / size)
                    shift = max(shift, abs(t - origin - k * size))
                    hits = steps.setdefault(first + k, {})
                    assert voice + 1 not in hits, f'two hits of voice {voice} on one step at {t} ms'
                    hits[voice + 1] = dynamics(velocity)
                    used += 1
        items, pos = [], 0
        for length in lengths:
            rec = pattern(length, {s - pos + 1: h for s, h in steps.items() if pos <= s < pos + length})
            number = next((n for n, r in patterns.items() if r == rec), len(patterns) + 1)
            patterns[number] = rec                          # identical bars are stored once
            items.append(number)
            pos += length
        assert max(steps) < pos
        sequences.append((timer, items))
    assert used == len(notes), f'{len(notes) - used} notes are in no part'
    return patterns, sequences, shift


def build(patterns, sequences):
    ram = bytearray(END - BASE)
    ptr = RECORDS

    def poke16(addr, value):
        ram[addr - BASE:addr - BASE + 2] = value.to_bytes(2, 'little')

    for table, records in (
            (0x0202, patterns),
            (0x02C8, {i + 1: item_list(*s) for i, s in enumerate(sequences)}),
            (0x038E, {1: item_list(sequences[0][0], range(1, len(sequences) + 1))})):
        for num, rec in records.items():
            assert ptr + len(rec) < END, 'SDS6 memory full'
            poke16(table + 2 * num, ptr)
            ram[ptr - BASE:ptr - BASE + len(rec)] = rec
            ptr += len(rec)
    ram[0] = 0xA5          # data valid
    ram[1] = 2             # MIDI on, General MIDI note map
    poke16(0x0202, ptr)    # end pointer
    return bytes(ram), ptr


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    with open(sys.argv[1], 'rb') as f:
        rom = f.read()
    if len(rom) != 0x4000 or rom[DEMO:DEMO + 4] == b'\xFF' * 4:
        raise SystemExit(f'{sys.argv[1]} is not a 16 KB SDS9 ROM image')
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), 'sds9_demo.syx')
    notes = read_demo(rom)
    patterns, sequences, shift = convert(notes)
    ram, end = build(patterns, sequences)
    with open(out, 'wb') as f:
        f.write(encode_sysex(ram))
    with open(os.path.splitext(out)[0] + '.bin', 'wb') as f:
        f.write(ram)
    print(f'{len(notes)} notes, largest shift {shift:.0f} ms, {len(patterns)} patterns, '
          f'{end - RECORDS} of {END - RECORDS} bytes used')
    for (name, *_), (timer, items) in zip(PARTS, sequences):
        print(f'  T={timer} display {111 - timer // 2}  {name}: {" ".join(f"{i:02}" for i in items)}')


if __name__ == '__main__':
    main()
