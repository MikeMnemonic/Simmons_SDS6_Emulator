# SDS6 demo drum piece

A short drum piece (5 patterns, 2 sequences, 1 song) that loads into the SDS6 as a SysEx dump.
It needs the MIDI firmware (`E52_midi.bin` / `F54_midi.bin`); the factory firmware has no SysEx load.

| File | What |
|---|---|
| `make_demo.py` | Builds the piece. Edit it to change the patterns, then run it again. |
| `sds6_demo.syx` | The SysEx dump (`F0 7D 53 02 ... F7`, 15366 bytes) |
| `sds6_demo.bin` | The same data as a raw 7680-byte image of RAM `$0200-$1FFF` (the cartridge block) |

## Contents

Channels follow the General MIDI note map, which the dump also turns on (MIDI mode 2):
1 kick, 2 snare, 3 side stick, 4 high tom, 5 mid tom, 6 low tom, 7 closed hi-hat, 8 open hi-hat.

| | |
|---|---|
| Pattern 01 | Groove A: kick and snare backbeat, 8th-note hi-hats |
| Pattern 02 | Groove B: offbeat kicks, 16th-note hi-hats, quiet extra snare hits, open hi-hat |
| Pattern 03 | Tom fill: two beats of groove, then snare and toms from high to low |
| Pattern 04 | Ending: kick, open hi-hat and low tom together |
| Pattern 05 | Intro: side stick and hi-hats |
| Sequence 01 | 05 05 01 01 01 02 01 03 |
| Sequence 02 | 02 02 02 03 02 02 03 04 |
| Song 01 | Sequence 01, then sequence 02 |

Tempo display 75 (about 100 BPM). All patterns are 32 steps, with quarter notes on steps 1, 9, 17 and 25.

**Loading replaces all patterns, sequences and songs in the SDS6.** Save anything you want to keep first.

## Rebuild

From the `Client (Python)` folder:

```
python demo/make_demo.py              # writes demo/sds6_demo.syx and demo/sds6_demo.bin
python demo/make_demo.py other.syx    # or another name (the .bin goes next to it)
```

## Load into the emulator

1. Start the emulator with the MIDI firmware:
   `python SDS6_Emulator.py E52_midi.bin F54_midi.bin --midi` (or run the exe).
2. Make sure the sequencer is stopped.
3. In a second terminal: `python dap_client.py loadsyx demo/sds6_demo.syx`
4. The display asks for **0**, then **1**, then **2**. Answer with the **PATTERN**, **SEQ** and **SONG**
   keys (as for a cartridge load), not the keypad. You have 60 s (`--wait` changes this).
   On the panel: PATTERN is 3rd in the bottom row (under CLEAR), SEQ is 4th in the top row,
   SONG is 4th in the bottom row (under SEQ).
5. The client sends the dump when the SDS6 replies "ready". The transfer takes about 5 s.
6. The display shows **AC** (loaded) or **EF** (failed). Press **RESET**.

## Play it

As in the manual (chapter 16): **PLAY**, **SONG**, **0** **1** on the keypad, **START**. **STOP** stops it.
For one sequence or pattern use **SEQ** or **PATTERN** instead of SONG, with its number (01-05).

The blue step keys (1, 5, 9 ... 29) fall on the hi-hat hits of the grooves. Kick and snare
land on steps 1, 9, 17 and 25, as in the manual's first pattern example.

## Load into a real SDS6

Use the helper in the firmware project (`Eprom/Reveng/E52_F44/tools`), with a MIDI interface
(`pip install mido python-rtmidi`):

```
python sds6_sysex.py ports                              # list the MIDI port names
python sds6_sysex.py put <in-port> <out-port> sds6_demo.bin
```

Answer the prompts with PATTERN, SEQ, SONG and press RESET after "AC", as above.
The `.syx` file can also be sent from any SysEx tool, but only after the load announce
(`F0 7D 53 04 F7`), the three keys, and the SDS6's "ready" reply (`F0 7D 53 03 F7`).
It must start within about 0.8 s of "ready".

# SDS9 factory demo

`sds9_demo.syx` is the built-in demonstration of the Simmons SDS9 (firmware 6.6), converted to an SDS6 song.
It loads in the same way as `sds6_demo.syx`, and also **replaces all patterns, sequences and songs**.

Play it with **PLAY**, **SONG**, **0** **1**, **ENTER**, **START**. It lasts about 64 s.

| File | What |
|---|---|
| `make_sds9_demo.py` | Converts the demo from an SDS9 ROM image: `python demo/make_sds9_demo.py <SDS9 ROM>`. The ROM is not included. |
| `sds9_demo.syx` | The SysEx dump (15366 bytes) |
| `sds9_demo.bin` | The same data as a raw image of RAM `$0200-$1FFF` |

SDS6 channels 1-6 are the SDS9 voices bass, snare, rim, high tom, mid tom and low tom. The dump turns on
the General MIDI note map (MIDI mode 2).

| Sequence | Tempo display | Patterns | Part |
|---|---|---|---|
| 01 | 80 | 01-07 | Intro |
| 02 | 68 | 08, 09 (24 steps) | Triplets |
| 03 | 79 | 10-13 | Groove |
| 04 | 82 | 14-29, some repeated | Tom fill, main groove and ending |

Song 01 plays sequences 01 to 04.

## Differences from the SDS9

- **Kits:** the SDS9 changes kit during the demo, which the SDS6 cannot store. The changes are:

  | Where | Kit |
  |---|---|
  | Start | A1 |
  | Before sequence 02 | B2 |
  | Before sequence 04 (bar 1 = tom fill) | A1 |
  | Sequence 04, before bar 2 | C5 |
  | During bar 6, then before bar 7 | B2, then C5 |
  | During bar 14, then before bar 15 | B2, then C5 |
  | During bar 19 (last three tom notes) | D1 |
- **Echo:** the echo repeats of some SDS9 kits are not included.
- **Timing:** notes are moved to the nearest step, by 14 ms at most. At the end the song is about 0.3 s
  ahead of the SDS9.
- **Dynamics:** each level becomes the nearest of the SDS6's nine values.

Tested in the emulator with the `_midi` and `_auto` ROMs: SysEx load, then the MIDI output of song 01 was compared
with the SDS9 data (362 notes). Not tested on a real SDS6.
