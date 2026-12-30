# Simmons SDS6 emulator (Python)

Emulates the SDS6 main PCB with the **confirmed** memory map from the schematics and the
E52/F54 firmware reverse engineering. It runs the factory firmware and the SDS6MON test monitor
in real time (1 MHz NMOS 6502, py65).

## Running

```
.venv\Scripts\python SDS6_Emulator.py E52.bin F54.bin                 factory firmware
.venv\Scripts\python SDS6_Emulator.py E44.bin F44.bin --voices        pre-MIDI factory firmware, with sound
.venv\Scripts\python SDS6_Emulator.py --image <SDS6MON.bin> --terminal  test monitor (console = UART)
```

**Tap inputs (E44/F44):** the TAP strip below the panel, or PC keys **1-8** (top row or numeric
pad), presses tap 1-8 = voice 1-8 (key code: row `$FE` of key columns `$20-$27`). When the
sequencer is stopped, the voice plays at once. While it runs (for example after entering a hit at switch-on,
or in the pattern editor) the tap also toggles that voice in the current step. The physical inputs
on a real unit are not identified. E52/F54 ignores the taps in its main loop; in the pattern editor
its leftover call sends the key column as a MIDI byte. Annotated source:
`Eprom/Reveng/E44_F44` (SVN).

**TAPQ build (E44/F44 tap option):** `tools/build.py` in `Eprom/Reveng/E44_F44` also builds
`build/E44_tapq.bin` / `F44_tapq.bin` (ca65 define `TAPQ`). It changes how a tap is recorded
while the sequencer runs:

- **Nearest step.** A tap in the second half of a step goes into the next step.
- **Set, not toggle.** A second tap never removes the hit; erase with the step buttons.
- **Heard once.** A hit moved into the next step is not triggered again when that step starts.
- **External sync:** the tap goes into the current step, as before.
- **No stray channel 8.** In the factory E44/F44, an NMI that lands while a running tap is clearing the S/H lines leaves the DAC at `$FF`. Channel 8, and sometimes others, then fires at full level; the pattern itself is stored correctly. This happens on about 4–5% of running taps, and TAPQ fixes it.

Taps while stopped, or during PLAY, behave as in the factory ROM. Details: `E44_F44/tap_entry.md`
(SVN). To run it:

```
.venv\Scripts\python SDS6_Emulator.py <SVN>\Eprom\Reveng\E44_F44\build\E44_tapq.bin <SVN>\Eprom\Reveng\E44_F44\build\F44_tapq.bin --voices --dbg <SVN>\Eprom\Reveng\E44_F44\build\SDS6_E44F44_tapq.dbg
```

Next to the exe, copy the pair as `E44_tapq.bin` + `F44_tapq.bin`: the firmware chooser lists it as a set
of its own.

`E52_midi.bin` / `F54_midi.bin` are the MIDIEXT build of the master source
(`Eprom/Reveng/E52_F44`, `tools/build.py` → `build/E52_mod.bin`, `F54_mod.bin`): a note-on per
drum hit (channel 10; note map chosen on the MIDI mode screen: ENTER 0 = SDS9 36 37 38 39 40 41 42 46, ENTER 2 = General MIDI 36 38 37 50 47 43 42 46) and SysEx dump/load. The MIDI OUT strip at the bottom of the panel
shows the output; turn MIDI on at idle with **ENTER** then **0** (`1` turns it off):

```
.venv\Scripts\python SDS6_Emulator.py E52_midi.bin F54_midi.bin --midi-out
```

With `--midi-out` the notes play on the Windows General MIDI synth (GM drums: 36 bass drum,
38 snare, 48/45/43 toms, 37 side stick, 39 hand clap, 42 closed hi-hat).

**AUTO build (one MIDI ROM for every unit):** `tools/build.py` in `Eprom/Reveng/E52_F54` also
builds `build/E52_auto.bin` / `F54_auto.bin` (ca65 defines `MIDIEXT` + `ACIA_AUTO`). It is the
MIDIEXT build, but it finds the 6850 itself at power-up and on every ABORT:

- **Where it looks:** the cartridge slot (`$2000`) first, then the Rev2 MIDI expansion
  (`$7000`). A MIDI cartridge board therefore wins when both are fitted.
- **No 6850:** MIDI output is dropped, and the unit runs as normal. The factory E52/F54 and MOD
  ROMs hang on a Rev1 board or a non-MIDI expansion.
- **Memory pack:** if the probe finds a memory pack, it puts the byte it wrote back. On Rev1,
  `$7000` mirrors cartridge `$3000`, and the pack's data is not changed.

Tested in this emulator on every combination of `--board rev1|rev2`, `--slot pack|midi|empty` and
`--no-midi-expansion`: it always runs, and it plays MIDI notes whenever a 6850 is fitted. The full
matrix is in `E52_F54/COMPATIBILITY.md` (SVN). To run it, for example on a Rev1 board with a MIDI
cartridge board:

```
.venv\Scripts\python SDS6_Emulator.py <SVN>\Eprom\Reveng\E52_F54\build\E52_auto.bin <SVN>\Eprom\Reveng\E52_F54\build\F54_auto.bin --board rev1 --slot midi --midi-out
```

Next to the exe, copy the pair as `E52_auto.bin` + `F54_auto.bin`: the firmware chooser lists it
as a set of its own.

| Option | Meaning |
|---|---|
| `--image FILE` | one 8 KB `$E000-$FFFF` image, or a 64 KB cc65 image |
| `--terminal` | console ⇄ 6850 UART: each key is sent as it is pressed (Enter = CR, Esc = `$1B` to stop an SDS6MON test), with local echo; with stdin redirected or off Windows, whole lines are sent with CR. SDS6MON's `F0 38 <text> F7` SysEx wrapper is taken off the output; input needs none |
| `--midi-port [N]` | the unit's MIDI sockets as a TCP port on this PC (default 4712): the raw 6850 bytes, for the SDS6 MIDI terminal (`Test/MIDI_TERMINAL` in SVN, `run.bat --emulator`) |
| `--board rev1\|rev2` | main board: `rev2` (MIDI, default) or `rev1` (`$4000-$7FFF` mirrors RAM + cartridge) |
| `--slot pack\|midi\|empty` | cartridge slot: memory pack (default), MIDI cartridge board (6850 at `$2000`) or empty |
| `--no-midi-expansion` | Rev2 without the MIDI expansion PCB's 6850 at `$7000` |
| `--dip N[,N]` | DIP switches SW1 that are ON. The factory firmware (E52/F54, E44/F44) treats **any** switch on as external sync (it then steps on every timer tick: 4x fast without a sync source). The rebuilt E52/F54 ROMs (`_midi`, `_cart`, `_auto`; FIX F10) test `SYNC_Y_N` only and ignore the switches |
| `--midi-out [DEVICE]` | play the MIDI output on a Windows MIDI device - default the built-in **Microsoft GS Wavetable Synth** (General MIDI, channel 10 = drum kit); DEVICE = index or part of the name |
| `--voices [synth\|midi\|DEVICE]` | sound for every **voice hit** (sample/hold 0-7), for any firmware, including E44/F44, which has no MIDI. Default `synth`: the General MIDI Standard kit sounds (notes 36 38 37 50 47 43 42 46) read at start-up from the Windows GM sound bank `C:\Windows\System32\drivers\gm.dls` - the samples the GS synth plays, at its velocity curve (velocity = level / 2, amplitude = (velocity/127)²) - played on one winmm waveOut channel per voice, 8 velocity steps: low latency. The bank is read from the local Windows installation only, never copied into the project or the exe; without it, simple synthesised drums are used. `midi` or a device name / index: GM drums on channel 10 (36 38 37 50 47 43 42 46, velocity = level / 2) on that MIDI device, the `--midi-out` device if given; the Microsoft GS Wavetable Synth adds a long delay. The hits are listed in the MIDI OUT strip |
| `--midi` | also print the MIDI output on the console (the panel's MIDI OUT strip always shows it) |
| `--ram FILE` | battery-backed RAM, loaded at start and saved on exit (default `sds6_ram.bin`, `--ram ""` for none) |
| `--irq-low US` | how long the IRQ oscillator holds `/IRQ` low per 400 µs period, default **200** (50 % duty). `/IRQ` is level sensitive, see below |
| `--fast` | run flat out (~1.2 MHz here) instead of real time |
| `--paused` | start paused (wait for the debugger) |
| `--dbg FILE` | cc65 debug file (from `tools/build.py`) so DAP clients can set source line breakpoints |
| `--port N` | DAP WebSocket port (default 4711) |
| `--host ADDR` | DAP listen address: default `127.0.0.1` (this PC only); `0.0.0.0` lets other machines connect (no authentication - trusted network only) |

Without a RAM file the user memory starts cleared (as after **Clear Clear Pattern Sequence Song**).
If memory ever shows as corrupt (E2, all LEDs flash on every key), use that key sequence, then ABORT.

## Single-file Windows exe

```
.venv\Scripts\python build_exe.py             -> dist\SDS6_Emulator.exe  (about 15 MB)
.venv\Scripts\python build_exe.py --console   same, with a console window for log output
```

The exe needs nothing installed. It contains Python, py65, websockets and Tk, but **no firmware**:
put the EPROM images in the same folder as the exe and double-click it.

- **Firmware next to the exe** (`rom_sets.py`): a 4 KB pair `E<nn><suffix>.bin` (U20, `$E000`) +
  `F<nn><suffix>.bin` (U21, `$F000`), e.g. `E52_midi.bin` + `F54_midi.bin` (the `MIDIEXT` build of
  `E52_F44`: note-on per hit, SDS9 / General MIDI note maps, SysEx dump/load), `E52.bin` + `F54.bin`
  or `E44.bin` + `F44.bin`; or one 8 KB image of `$E000-$FFFF`. One set runs straight away. With
  several, a dialog asks which one (the `_midi` set is preselected). With none, an error box says
  what to put there. Files without a reset vector in `$E000-$FFFF` and `sds6_ram*.bin` are ignored.
- MIDI output plays on the Microsoft GS Wavetable Synth (General MIDI) by default; `--no-midi-out`
  turns it off. Turn MIDI on in the firmware with ENTER at switch-on, then 0 (SDS9 notes) or 2
  (General MIDI notes).
- The battery RAM is kept in `sds6_ram.bin` next to the exe.
- Every command line option works as for `SDS6_Emulator.py`; ROM arguments or `--image` skip the
  search, and the DAP debugger listens on port 4711 as usual.

PyInstaller is only needed to build it (`build_exe.py` installs it into the venv if missing). The
build checks that no `.bin` file ended up inside the exe. After rebuilding the firmware, copy
`E52_F44/build/E52_mod.bin` / `F54_mod.bin` next to the exe as `E52_midi.bin` / `F54_midi.bin`.

## Playing the E52/F54 firmware

The E52/F54 key sequences are the user manual's (verified by running them in this emulator). Press ABORT first to return to the switch-on state. NN = two digits on the keypad.
A step "hit" is the selected channel button (left column) + a position button.

| To | Press |
|---|---|
| program a new pattern | enter hits straight away, then **STORE PATTERN NN ENTER** |
| edit pattern NN | **PROG PATTERN NN ENTER**: loads NN and loops it while you edit; step keys toggle hits, LOOP + position = loop line, EXT SH + position = extended short, START + position = rotate, SET DYNAM d + hits = dynamics, TEMPO = x2, CLEAR clears loop line / dynamics / hits, STORE PATTERN NN ENTER saves |
| play pattern NN | **PLAY PATTERN NN START** (once) or **PLAY PATTERN NN LOOP START** (continuous); while it plays, NN START queues the next pattern |
| program a sequence | **PROG SEQ PLAY**, PATTERN NN, PATTERN NN, … THEN PATTERN NN … ENTER count TIMES, STOP (adds SP), **STORE SEQ NN ENTER** |
| edit sequence NN | **PROG SEQ NN ENTER TEMPO**, then as above |
| play sequence NN | **PLAY SEQ NN START** (once) or **LOOP** |
| program a song | **PROG SONG PLAY**, SEQ NN, SEQ NN, …, **STORE SONG NN ENTER** |
| play song NN | **PLAY SONG NN ENTER START** |
| show | **SHOW** (memory map), SHOW PATTERN / SEQ / SONG (numbers used), … NN ENTER, THEN steps through |
| clear | **CLEAR PATTERN / SEQ / SONG NN ENTER** |
| tempo readout | **TEMPO** |
| MIDI on (SDS9 notes) / on (General MIDI notes) / off | **ENTER 0** / **ENTER 2** then any key / **ENTER 1** then any key |

Display codes: UN undefined, SP stop, AC all cleared, E2 corrupt memory, E3 sequence/song too
long, E4 memory full, E5 too many dynamics (shown as "ES"), E6 empty sequence, E7 number 00.

## Hardware model

| File | Hardware |
|---|---|
| `sds6_machine.py` | CPU, IRQ (RC oscillator ~2.5 kHz, level sensitive), NMI (VIA ~IRQ), run thread with real-time pacing, breakpoints, battery RAM |
| `peripherals/sds6_bus.py` | address decode: RAM `$0000`, cartridge `$2000`, ACIA `$7000`, panel I/O `$8000`/`$C000`, VIA `$8080`, S/H `$8090`, DIP/sync `$9000`/`$D000`, EPROMs `$E000` (mirror `$A000`) |
| `peripherals/via_6522.py` | 6522: DAC on port A, tempo comparator on PB7, Timer 1 / Timer 2 (step clock → NMI) |
| `peripherals/uart_6850.py` | 6850 at 31250 baud with byte timing, overrun, optional loopback |
| `peripherals/panel_io.py` | display latches (matrix `$8010`/`$8020`, LEDs/digits `$8030`), keyboard column scan (rows `$8008`/`$8004`/`$8000`), sample/hold outputs (a line samples DAC writes up to 50 µs after its strobe - assumed, it fits both firmwares' trigger code), DIP/sync |
| `peripherals/drum_synth.py` | `--voices`: S/H 0-7 hits → drum sounds on waveOut |
| `peripherals/gm_dls.py` | reads the GM Standard drum kit from `gm.dls` (DLS level 1: regions, loops, EG1 decay) |
| `peripherals/voice_out.py` | `--voices midi`: S/H 0-7 hits → GM drum notes |
| `peripherals/keymap.py` | panel button → key code (column, row) |
| `led_matrix.py`, `seven_segment.py`, `matrix_switch.py`, `keyboard.py`, `numeric_keypad.py`, `tap_inputs.py` | views used by the Tk control panel |
| `peripherals/control_panel.py` | the Tk front panel, drawn on one canvas after a photo of the real unit: matrix glass with the printed grid and pattern numbers, bar markers, beat brackets, bracketed keys with LEDs, tempo knobs, keypad. Click a key to press it (it stays down while the mouse button is held, at least 120 ms), click an LED to toggle that hit, drag a knob to turn it |

The tempo pots (COARSE, with FINE ±16) drive the comparator input, so the firmware reads them
through its own ADC routine.

**IRQ.** The ~2.5 kHz IRQ comes from a 7404 RC ring oscillator (U4A-C, R6 68 Ω, C10 4.7 µF)
whose output drives the CPU's `/IRQ` directly: no latch, no acknowledge. So `/IRQ` is a square
wave, and the 6502 takes an IRQ whenever the line is low and I is clear. The emulator models
that level: a tick that arrives inside an NMI or an SEI section is still served if I clears
while the line is low, and a handler that returns while the line is low is entered again.
The low time is half the period (50 % duty; `--irq-low`, default 200 µs; a changed oscillator
period keeps the duty). The factory handlers (E44/F44, E52/F54 and the MIDIEXT / CART builds)
take at least 217 cycles, so they are entered once per period. Keep it that way: the 11 NOPs in
the factory IRQ scan are part of those 217 cycles, and SDS6MON pads its handler for the same reason.

## Key and LED map

All 20 function keys (`peripherals/keymap.py`) and the key LEDs (`keyboard.py`) are derived from
the firmware key handlers and cross-checked against the user manual:

- Key column `$20-$24` = one 2x2 block of the panel; LED register `$8030+(column-$20)`.
- Each LED register holds 4 keys as bit pairs (row `$7F/$BF/$DF/$EF` = slot 0-3):
  red = bit `7-2*slot`, green = bit `6-2*slot`.
- Power-up shows exactly the manual's 8 green keys (Program Play Clear Store Show Tempo Dump
  Load); a pressed key turns red and the next options turn green ("options green, done red").

## What is not confirmed yet

- **Abort at power-up**: the manual says Abort glows orange; E52/F54 leaves its LED bits off at
  idle (green inside menus). Probably a manual/firmware revision difference.
- (Confirmed by the owner) the **extra LED** next to the digits follows the right digit register's
  DP bit (`$8036` bit 7); the right digit itself shows no decimal point.
- The DAP debugger's source-line breakpoints still use a placeholder mapping.

## Remote debugging (DAP over WebSocket)

**Full instructions: [DEBUGGING.md](DEBUGGING.md)** (building with debug info, starting the emulator,
`dap_client.py`, the protocol, remote use, pitfalls).

`ws://<host>:<port>/debug/` - Debug Adapter Protocol messages, each framed as
`Content-Length: N



{json}` in one WebSocket message. Supported requests:

| Request | Notes |
|---|---|
| `initialize` | reports `supportsInstructionBreakpoints`, `supportsReadMemoryRequest` |
| `launch` | `roms: [{"address": "E000", "data": "<base64>"}, ...]` uploads 4 KB / 8 KB images (or `"path"` for a file on the emulator PC); resets the CPU; `stopOnEntry: false` runs at once |
| `attach` | connect to the running machine without loading or resetting (optional `dbg` / `dbgFile`) |
| `setBreakpoints` | source line breakpoints: `source.path` (matched by file name) + `breakpoints[].line`; needs the cc65 debug file (launch `"dbgFile"` path or `"dbg"` base64, or the `--dbg` option). A line without code moves to the next line with code; the reply gives the actual `line` and `instructionReference` |
| `setInstructionBreakpoints` | `breakpoints: [{"instructionReference": "0xFB14"}]` - address breakpoints; a hit sends a `stopped` event with reason `breakpoint` |
| `continue`, `pause`, `next` / `stepIn` | run, stop (event `pause`), one instruction (event `step`) |
| `stackTrace`, `scopes`, `variables` | PC (`instructionPointerReference`), A X Y SP P, cycle / IRQ / NMI counts |
| `readMemory` | `memoryReference` + `count`: RAM, cartridge and ROM (I/O addresses read as 0, no side effects) |
| `uartInput`, `disconnect` | type into the 6850; disconnect pauses the CPU |

With debug info loaded, `stackTrace` also reports the source file and line. The master source build
(`tools/build.py`) writes `build/SDS6_E52F54_*.dbg`. `tests/test_dap.py` is a complete client example:
upload ROMs (+ .dbg), break at MainLoop by address and by source line, inspect, step, run, pause.

## Tests

```
.venv\Scripts\python -m unittest discover -s tests -v
```

Factory firmware: boot, IRQ/NMI rates, PROG/PATTERN menus, matrix step button, tempo pot.
E44/F44 (`PreMidiFirmware`): a tap while stopped plays the voice only; a tap while running records it.
SDS6MON (if `SDS6MON_BIN` or the SVN build path exists): banner, display rows, switch test,
cartridge test, the numbers drawn on the matrix by `N 07` / `N 10` / `N 11` (and cleared by the
next test). Power-up RAM test (`MonitorPowerUp`, ~45 s): digits count pages 02-1F then
`PA`, VIA left as `setup_via` set it, `N 12` retention pass / fail report, and stuck RAM bits
in the main RAM, stack page and zero page (fail display, terminal report, halt). Panel keypad
(`MonitorKeypad`, ~25 s): digits + ENTER run a test, ABORT clears the entry / stops a test (but
is just a key in the switch test), decimal test numbers, and a key held from power-up blocks the
keypad until it is released.
