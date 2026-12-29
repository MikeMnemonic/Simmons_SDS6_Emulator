"""Simmons SDS6 emulator launcher.

  python SDS6_Emulator.py E52.bin F54.bin            factory firmware (U20 $E000, U21 $F000)
  python SDS6_Emulator.py E52_midi.bin F54_midi.bin --midi
        MIDIEXT firmware (note-on per hit, SysEx dump/load) with a MIDI monitor;
        turn MIDI on with ENTER then 0 at idle
  python SDS6_Emulator.py --image E52F54.bin         one 8 KB image at $E000
  python SDS6_Emulator.py --image SDS6MON.bin --terminal
        (a 64 KB cc65 image is accepted too: $E000-$FFFF is used)

Options:
  --terminal     connect this console to the 6850 UART (31250 baud port) - for the SDS6MON test
                 monitor: each key is sent as it is pressed (Esc included) with local echo, UART
                 output is printed (stdin redirected / not Windows: lines, each sent with CR)
  --board rev1|rev2  main board (default rev2; rev1: $4000-$7FFF mirrors RAM + cartridge)
  --slot pack|midi|empty  cartridge slot: memory pack (default), MIDI board (6850 at $2000), empty
  --no-midi-expansion  Rev2 without the MIDI expansion PCB's 6850 at $7000
  --dip N[,N]    DIP switches SW1 that are ON. The factory ROMs treat any switch on as external
                 sync (they then step on every timer tick, i.e. 4x fast without a sync source);
                 the rebuilt E52/F54 ROMs (FIX F10) test SYNC_Y_N only and ignore the switches
  --midi-out [DEVICE]  play the MIDI output on a Windows MIDI device (default: Microsoft GS
                 Wavetable Synth, a General MIDI player: channel 10 = GM drum kit)
  --voices [synth|midi|DEVICE]  sound for every voice hit (sample/hold 0-7), any firmware, also
                 E44/F44 (no MIDI): built-in low-latency drum sounds (default), or GM drums on a
                 MIDI device ('midi' = the --midi-out / first device; the GS synth is slow)
  --midi-port [N]  the unit's MIDI sockets as a local TCP port (default 4712), for the SDS6 MIDI
                 terminal: midi_terminal.py --emulator [N]
  --midi         also print the MIDI output on the console (the panel always shows it)
  --ram FILE     battery-backed RAM file, loaded at start and saved on exit
                 (default sds6_ram.bin; --ram "" for none)
  --irq-low US   how long the ~2.5 kHz IRQ oscillator holds /IRQ low per 400 us period
                 (default 200 = 50 % duty; /IRQ is level sensitive)
  --fast         run flat out instead of real time (1 MHz)
  --paused       start paused (wait for a debugger 'continue')
  --dbg FILE     cc65 debug file for source line breakpoints (e.g. E52_F44/build/SDS6_E52F54_mod.dbg)
  --port N       DAP WebSocket port (default 4711)
  --host ADDR    DAP listen address (default 127.0.0.1; 0.0.0.0 for remote debugging)

Single-file distribution (build_exe.py -> dist/SDS6_Emulator.exe): the exe contains no firmware.
When no ROMs are given it runs the set found next to it (a pair like E52_midi.bin + F54_midi.bin,
or an 8 KB image) and asks which one when there are several (rom_sets.py). It keeps the battery
RAM in sds6_ram.bin next to the exe and plays MIDI on the GM synth unless --no-midi-out is given.
"""
import argparse
import atexit
import os
import sys
from threading import Thread

from dap_server import SDS6DebugServer

FROZEN = getattr(sys, 'frozen', False)               # running as the PyInstaller exe


def load_image(server, path):
    data = open(path, 'rb').read()
    if len(data) == 0x10000:                # cc65 64K image: take the EPROM part
        data = data[0xE000:]
    if len(data) != 0x2000:
        print(f"Error: {path} must be 8 KB ($E000-$FFFF) or a 64 KB image", file=sys.stderr)
        return False
    server.machine.load_rom(data, 0xE000)
    return True


def start_terminal(server):
    """Console <-> 6850 UART. On a Windows console every key is sent as it is pressed (Enter = CR,
    Esc = $1B, Backspace = $08), with local echo since SDS6MON does not echo; arrow / function
    keys are ignored. Elsewhere (or with stdin redirected) whole lines are sent, each with a CR."""
    def show(text):
        sys.stdout.write(text)
        sys.stdout.flush()

    server.uart_echo = lambda b: show(chr(b) if b != 0x0D else '\n')
    try:
        import msvcrt
    except ImportError:
        msvcrt = None

    def keys():
        while True:
            ch = msvcrt.getwch()
            if ch in ('\x00', '\xe0'):              # arrow / function key: second code follows
                msvcrt.getwch()
                continue
            if ord(ch) > 0x7F:
                continue
            server.provide_uart_input(ch)
            if ch == '\r':                          # local echo
                show('\n')
            elif ch == '\x08':
                show('\b \b')
            elif ch >= ' ':
                show(ch)

    def lines():
        for line in sys.stdin:
            server.provide_uart_input(line.rstrip('\r\n') + '\r')

    per_key = msvcrt is not None and sys.stdin is not None and sys.stdin.isatty()
    Thread(target=keys if per_key else lines, name='UART terminal', daemon=True).start()


def start_midi_monitor(server):
    """Also print the decoded MIDI output on the console (the panel has its own strip)."""
    server.midi.listeners.append(lambda text: print('MIDI', text, flush=True))


def open_midi_device(device):
    from peripherals.midi_out import MidiOut, list_devices
    try:
        out = MidiOut(device or None)
    except OSError as e:
        print(f"MIDI out not available: {e}", file=sys.stderr)
        return None
    print(f"MIDI device {out.name}   (devices: {', '.join(list_devices())})")
    atexit.register(out.close)
    return out


def start_midi_out(server, out):
    """The 6850 MIDI OUT -> the MIDI device."""
    server.midi.message_listeners.append(out.send)


def start_voices(server, out):
    """Every voice hit (S/H 0-7) -> a GM drum note on the MIDI device: sound for any firmware,
    including E44/F44, which has no MIDI. Also listed in the panel's MIDI OUT strip."""
    from peripherals.voice_out import VoiceOut
    voices = VoiceOut(out)
    voices.listeners.append(lambda n, vel: server.midi.log(f'Voice {n}            vel {vel:3d}'))
    server.machine.panel.on_voice = voices


def start_drum_synth(server):
    """Every voice hit (S/H 0-7) -> the built-in low-latency drum sounds (waveOut)."""
    from peripherals.drum_synth import DrumSynth
    try:
        synth = DrumSynth()
    except OSError as e:
        print(f"Drum sounds not available: {e}", file=sys.stderr)
        return

    def hit(line, level):
        synth(line, level)
        if line < 8 and level:
            server.midi.log(f'Voice {line + 1}            level ${level:02X}')
    server.machine.panel.on_voice = hit
    atexit.register(synth.close)


def main():
    parser = argparse.ArgumentParser(description="Simmons SDS6 emulator")
    parser.add_argument("rom1", nargs="?", help="EPROM U20 image, 4 KB ($E000)")
    parser.add_argument("rom2", nargs="?", help="EPROM U21 image, 4 KB ($F000)")
    parser.add_argument("--image", help="8 KB $E000-$FFFF image (or 64 KB cc65 image)")
    default_ram = (os.path.join(os.path.dirname(sys.executable), "sds6_ram.bin") if FROZEN
                   else "sds6_ram.bin")
    parser.add_argument("--ram", default=default_ram, help="battery-backed RAM file")
    parser.add_argument("--terminal", action="store_true", help="console <-> 6850 UART")
    parser.add_argument("--midi-port", nargs="?", const=4712, type=int, metavar="N",
                        help="the unit's MIDI sockets as a local TCP port (default 4712), for "
                             "midi_terminal.py --emulator")
    parser.add_argument("--midi", action="store_true", help="also print the MIDI output on the console")
    parser.add_argument("--midi-out", nargs="?", const="", metavar="DEVICE",
                        help="play the MIDI output on a Windows MIDI device (default: the first one, "
                             "Microsoft GS Wavetable Synth); DEVICE = index or part of the name")
    parser.add_argument("--voices", nargs="?", const="synth", metavar="synth|midi|DEVICE",
                        help="sound for every voice hit (sample/hold 0-7), for any firmware, e.g. "
                             "E44/F44 (no MIDI): built-in low-latency drum sounds (default), or 'midi' "
                             "/ a MIDI device name or index = GM drums on that device (slow: the "
                             "Microsoft GS synth adds a long delay; the --midi-out device if given)")
    parser.add_argument("--no-midi-out", action="store_true",
                        help="exe: do not play the MIDI output (it is on by default in the exe)")
    parser.add_argument("--board", choices=["rev2", "rev1"], default="rev2",
                        help="main board: rev2 (MIDI, default) or rev1 ($4000-$7FFF mirrors RAM/cartridge)")
    parser.add_argument("--slot", choices=["pack", "midi", "empty"], default="pack",
                        help="cartridge slot: memory pack (default), MIDI board (6850 at $2000) or empty")
    parser.add_argument("--no-midi-expansion", action="store_true",
                        help="Rev2 without the MIDI expansion PCB's 6850 at $7000")
    parser.add_argument("--dip", default="", metavar="N[,N]",
                        help="DIP switches SW1 that are ON, e.g. --dip 1 (note: the factory firmware treats any "
                             "switch on as external sync; the rebuilt E52/F54 ROMs ignore them)")
    parser.add_argument("--irq-low", type=int, metavar="US",
                        help="how long the ~2.5 kHz IRQ oscillator holds /IRQ low per 400 us period "
                             "(default 200 = 50 %% duty). /IRQ is "
                             "level sensitive: a handler that returns while it is low is entered again")
    parser.add_argument("--fast", action="store_true", help="run as fast as possible")
    parser.add_argument("--paused", action="store_true", help="start paused")
    parser.add_argument("--dbg", metavar="FILE",
                        help="cc65 debug file (ld65 --dbgfile) for source line breakpoints")
    parser.add_argument("--port", type=int, default=4711, help="DAP WebSocket port")
    parser.add_argument("--host", default="127.0.0.1",
                        help="DAP listen address (default local only; 0.0.0.0 = reachable from other "
                             "machines - no authentication, use on a trusted network only)")
    args = parser.parse_args()
    if args.irq_low is not None:
        import sds6_machine
        if not 1 <= args.irq_low < sds6_machine.IRQ_NOMINAL_PERIOD:
            parser.error(f"--irq-low must be 1-{sds6_machine.IRQ_NOMINAL_PERIOD - 1} us")
        sds6_machine.IRQ_LOW = args.irq_low
    if FROZEN and not (args.image or args.rom1 or args.rom2):
        from rom_sets import choose_rom_set              # the firmware next to the exe
        chosen = choose_rom_set(os.path.dirname(sys.executable))
        if not chosen:
            sys.exit(1)
        if len(chosen) == 1:
            args.image = chosen[0]
        else:
            args.rom1, args.rom2 = chosen
    if FROZEN and args.midi_out is None and not args.no_midi_out:
        args.midi_out = ""                            # the exe plays on the GM synth by default

    server = SDS6DebugServer(host=args.host, port=args.port, board=args.board, slot=args.slot,
                             midi_expansion=not args.no_midi_expansion)
    machine = server.machine

    if args.image:
        if not load_image(server, args.image):
            sys.exit(1)
    elif args.rom1 and args.rom2:
        if not (server.load_rom(args.rom1, 0xE000) and server.load_rom(args.rom2, 0xF000)):
            print("Fatal: could not load the ROM files.", file=sys.stderr)
            sys.exit(1)
    elif args.rom1 or args.rom2:
        print("Error: give BOTH ROM files (U20 U21), or --image, or nothing.", file=sys.stderr)
        sys.exit(1)
    else:
        print("No ROMs given: waiting for a VS Code launch configuration.")

    if args.dbg and not server.load_debug_info(args.dbg):
        print(f"Warning: debug info {args.dbg} not loaded", file=sys.stderr)
    if args.ram:
        machine.load_ram(args.ram)
        atexit.register(machine.save_ram, os.path.abspath(args.ram))
    machine.realtime = not args.fast
    for n in filter(None, args.dip.split(',')):     # $D000: D3 = SW1-1, D2 = SW1-2, D1 = SW1-3; on = 0
        machine.panel.dip_sync &= ~(1 << (4 - int(n))) & 0xFF
    if args.midi_port is not None:
        from peripherals.midi_socket import MidiSocket
        try:
            server.midi_socket = MidiSocket(server.provide_uart_input, args.midi_port)
        except OSError as e:
            sys.exit(f"Error: MIDI port {args.midi_port} not available: {e}")
        atexit.register(server.midi_socket.close)
    if args.terminal:
        start_terminal(server)
        server.control_panel.midi_monitor = None   # monitor text, not MIDI
    elif args.midi:
        start_midi_monitor(server)
    midi_out = args.midi_out is not None and not args.terminal
    voices_midi = args.voices is not None and args.voices != 'synth'
    if midi_out or voices_midi:
        device = open_midi_device(args.midi_out if midi_out else
                                  ('' if args.voices == 'midi' else args.voices))
        if device and midi_out:
            start_midi_out(server, device)
        if device and voices_midi:
            start_voices(server, device)
    if args.voices == 'synth':
        start_drum_synth(server)

    if args.image or args.rom1:
        machine.reset()
        if not args.paused:
            machine.start()

    Thread(target=server.start, name="SDS6 DAP Server", daemon=True).start()
    # The CPU thread never sleeps when the PC cannot keep up, and every canvas call of the window then
    # waits one switch interval for the interpreter lock: at the default 5 ms a redraw takes up to 1 s.
    sys.setswitchinterval(0.0005)
    server.control_panel.run()
    machine.shutdown()      # window closed: stop the CPU before the atexit handlers (RAM save, MIDI close)


if __name__ == "__main__":
    main()
