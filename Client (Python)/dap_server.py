import base64
import json
import os
from threading import Lock

from websockets.sync.server import serve

from peripherals import (
    DualSevenSegmentDisplay,
    KeyboardPeripheral,
    LedMatrixDisplay,
    MatrixSwitch,
    NumericKeypad,
    SDS6ControlPanel,
    TapInputs,
)
from debuginfo import DebugInfo
from peripherals.midi_monitor import MidiMonitor
from peripherals.terminal_text import TerminalText
from sds6_machine import SDS6Machine


class SDS6DebugServer:
    """SDS6 emulator with a DAP (Debug Adapter Protocol) server over WebSocket.

    The hardware is SDS6Machine (confirmed memory map, IRQ/NMI, VIA, ACIA, panel I/O);
    the control panel views read the panel I/O and press real key codes.
    """

    def __init__(self, host='127.0.0.1', port=4711, board='rev2', slot='pack', midi_expansion=True):
        self.host = host
        self.port = port
        self.client_socket = None
        self.running = False
        self._send_lock = Lock()
        self.debug_info = None              # cc65 .dbg: source line <-> address
        self._source_bps = {}               # source file name -> set of addresses
        self._instruction_bps = set()
        self.uart_echo = None               # callback(byte) for a local terminal
        self.midi_socket = None             # raw 6850 bytes to / from another program
        self.terminal_text = TerminalText()  # takes SDS6MON's SysEx wrapper off
        self.midi = MidiMonitor()           # MIDI OUT decoder, shown on the control panel

        self.machine = SDS6Machine(uart_output=self._uart_output, board=board, slot=slot,
                                   midi_expansion=midi_expansion)
        self.machine.on_stop = self._on_machine_stop
        panel = self.machine.panel
        self.display = LedMatrixDisplay(panel)
        self.seven_segment = DualSevenSegmentDisplay(panel)
        self.matrix_switch = MatrixSwitch(panel)
        self.keypad = NumericKeypad(panel)
        self.keyboard = KeyboardPeripheral(panel)
        self.taps = TapInputs(panel)
        self.uart = self.machine.acia
        self.control_panel = SDS6ControlPanel(
            self.keypad, self.seven_segment, self.display, self.matrix_switch, self.keyboard)
        self.control_panel.tap_inputs = self.taps
        self.control_panel.on_potentiometer = self._set_tempo_pot
        self.control_panel.midi_monitor = self.midi

    @property
    def mpu(self):
        return self.machine.mpu

    @property
    def breakpoints(self):
        return self.machine.breakpoints

    def _set_tempo_pot(self, coarse, fine):
        self.machine.via.tempo_pot = max(0, min(255, coarse + (fine - 128) // 8))

    # -------------------------------------------------------------- UART
    def _uart_output(self, value):
        self.midi.feed(value)
        if self.midi_socket:
            self.midi_socket.send(value)
        for b in self.terminal_text.unwrap(value):
            if self.uart_echo:
                self.uart_echo(b)
            self.send_output_event(chr(b))

    def provide_uart_input(self, data):
        self.uart.provide_input(data)

    # -------------------------------------------------------------- ROMs
    def load_rom(self, file_path, start_address, data=None):
        """Load a 4 KB (U20 / U21) or 8 KB ($E000-$FFFF) image, from a file or from bytes
        (a ROM uploaded by a remote debug client)."""
        name = "uploaded ROM" if data is not None else os.path.basename(file_path or "")
        if data is None:
            path = os.path.abspath(file_path)
            if not os.path.exists(path):
                self.send_output_event(f"Error: ROM not found at {path}\n", "stderr")
                return False
            data = open(path, "rb").read()
        if len(data) not in (0x1000, 0x2000) or not 0xE000 <= start_address <= 0x10000 - len(data):
            self.send_output_event(f"Error: {name} must be 4096 or 8192 bytes inside $E000-$FFFF.\n", "stderr")
            return False
        self.machine.load_rom(data, start_address)
        self.send_output_event(f"Loaded {name} ({len(data)} bytes) to ${start_address:04X}\n")
        return True

    def _load_rom_entry(self, rom):
        """launch argument entry: {"address": "E000", "path": "..."} or {"address": ..., "data": base64}."""
        try:
            address = int(str(rom.get("address", "E000")).replace("$", "").replace("0x", ""), 16)
            data = base64.b64decode(rom["data"]) if "data" in rom else None
        except (ValueError, TypeError) as e:
            self.send_output_event(f"Error: bad ROM entry ({e})\n", "stderr")
            return False
        return self.load_rom(rom.get("path"), address, data)

    def load_debug_info(self, path=None, data=None):
        """cc65 debug file (ld65 --dbgfile): a path on this PC or base64 text from the client."""
        try:
            if data is not None:
                self.debug_info = DebugInfo(base64.b64decode(data).decode('utf-8', 'replace'))
            else:
                self.debug_info = DebugInfo.load(path)
        except (OSError, ValueError, KeyError) as e:
            self.debug_info = None
            self.send_output_event(f"Error: debug info not loaded ({e})\n", "stderr")
            return False
        self.send_output_event(f"Debug info: {len(self.debug_info.line_addr)} source lines with code\n")
        return True

    def _apply_breakpoints(self):
        bps = set(self._instruction_bps)
        for addrs in self._source_bps.values():
            bps |= addrs
        self.machine.breakpoints.clear()
        self.machine.breakpoints.update(bps)

    def update_reset_vector(self):
        self.machine.reset()
        self.send_output_event(f"Reset: PC = ${self.mpu.pc:04X}\n")

    # -------------------------------------------------------------- DAP transport
    def send_response(self, request, body=None, success=True, message=None):
        response = {"seq": 0, "type": "response", "request_seq": request["seq"],
                    "success": success, "command": request["command"]}
        if body is not None:
            response["body"] = body
        if message is not None:
            response["message"] = message
        self._write_msg(response)

    def send_event(self, event_name, body=None):
        event = {"seq": 0, "type": "event", "event": event_name}
        if body is not None:
            event["body"] = body
        self._write_msg(event)

    def send_output_event(self, text, category="console"):
        self.send_event("output", {"output": text, "category": category})

    def _write_msg(self, obj):
        if not self.client_socket:
            return
        try:
            json_str = json.dumps(obj)
            header = f"Content-Length: {len(json_str.encode('utf-8'))}\r\n\r\n"
            with self._send_lock:           # the CPU thread sends "stopped" events too
                self.client_socket.send(header + json_str)
        except Exception:
            pass

    def _on_machine_stop(self, reason):
        self.send_event("stopped", {"reason": reason, "threadId": 1})

    # -------------------------------------------------------------- DAP requests
    def handle_request(self, request):
        command = request.get("command")
        m = self.machine

        if command == "initialize":
            self.send_response(request, body={
                "supportsConfigurationDoneRequest": True,
                "supportsInstructionBreakpoints": True,
                "supportsReadMemoryRequest": True,
            })

        elif command == "launch":
            args = request.get("arguments", {})
            roms = args.get("roms", [])
            m.pause()
            if roms and not all(self._load_rom_entry(r) for r in roms):
                self.send_response(request, success=False, message="DAP ROM payload failed.")
                return
            if "dbg" in args or "dbgFile" in args:
                self.load_debug_info(args.get("dbgFile"), args.get("dbg"))
            self.update_reset_vector()
            self.send_response(request)
            if not args.get("stopOnEntry", True):
                m.start()

        elif command == "attach":
            # connect to the machine as it is: no ROM load, no reset (optionally load a .dbg)
            args = request.get("arguments", {})
            if "dbg" in args or "dbgFile" in args:
                self.load_debug_info(args.get("dbgFile"), args.get("dbg"))
            self.send_response(request)

        elif command == "setBreakpoints":
            # source line breakpoints, mapped to addresses with the cc65 .dbg (launch "dbgFile"/"dbg")
            args = request.get("arguments", {})
            source = args.get("source", {})
            src = source.get("path") or source.get("name") or ""
            result, addrs = [], set()
            for bp in args.get("breakpoints", []):
                line = int(bp.get("line", 0))
                hit = self.debug_info.resolve(src, line) if self.debug_info else None
                if hit is None:
                    msg = "no debug info loaded" if self.debug_info is None else "no code at or after this line"
                    result.append({"verified": False, "line": line, "message": msg})
                    continue
                actual, addr = hit
                addrs.add(addr)
                result.append({"verified": True, "line": actual, "source": source,
                               "instructionReference": f"0x{addr:04X}"})
            self._source_bps[src.replace("\\", "/").split("/")[-1].lower()] = addrs
            self._apply_breakpoints()
            self.send_response(request, body={"breakpoints": result})

        elif command == "setInstructionBreakpoints":
            # address breakpoints: instructionReference "0xFB14" (+ optional offset)
            self._instruction_bps = set()
            result = []
            for bp in request.get("arguments", {}).get("breakpoints", []):
                try:
                    addr = (int(str(bp["instructionReference"]), 0) + int(bp.get("offset", 0))) & 0xFFFF
                    self._instruction_bps.add(addr)
                    result.append({"verified": True, "instructionReference": f"0x{addr:04X}"})
                except (KeyError, ValueError):
                    result.append({"verified": False, "message": "bad instructionReference"})
            self._apply_breakpoints()
            self.send_response(request, body={"breakpoints": result})

        elif command == "readMemory":
            args = request.get("arguments", {})
            try:
                start = (int(str(args["memoryReference"]), 0) + int(args.get("offset", 0))) & 0xFFFF
                count = max(0, min(int(args.get("count", 0)), 0x10000 - start))
            except (KeyError, ValueError):
                self.send_response(request, success=False, message="bad memoryReference")
                return
            data = self._read_memory(start, count)
            self.send_response(request, body={"address": f"0x{start:04X}",
                                              "data": base64.b64encode(data).decode("ascii")})

        elif command == "configurationDone":
            self.send_response(request)
            self.send_event("stopped", {"reason": "entry", "threadId": 1})

        elif command == "threads":
            self.send_response(request, body={"threads": [{"id": 1, "name": "SDS6 Main CPU"}]})

        elif command == "stackTrace":
            frame = {"id": 1, "name": f"PC: ${m.mpu.pc:04X}", "line": 0, "column": 0,
                     "instructionPointerReference": f"0x{m.mpu.pc:04X}"}
            where = self.debug_info.source_of(m.mpu.pc) if self.debug_info else None
            if where:
                path, line = where
                frame.update({"line": line, "column": 1,
                              "source": {"name": path.replace("\\", "/").split("/")[-1], "path": path}})
            frames = [frame]
            self.send_response(request, body={"stackFrames": frames, "totalFrames": 1})

        elif command == "scopes":
            self.send_response(request, body={"scopes": [
                {"name": "Registers", "variablesReference": 100, "expensive": False}]})

        elif command == "variables":
            mpu = m.mpu
            vars_list = [{"name": n, "value": v, "variablesReference": 0} for n, v in (
                ("PC", f"${mpu.pc:04X}"), ("A", f"${mpu.a:02X}"), ("X", f"${mpu.x:02X}"),
                ("Y", f"${mpu.y:02X}"), ("SP", f"${mpu.sp:02X}"), ("P", f"${mpu.p:02X}"),
                ("cycles", str(mpu.processorCycles)), ("IRQs", str(m.irq_count)),
                ("NMIs", str(m.nmi_count)))]
            self.send_response(request, body={"variables": vars_list})

        elif command in ("next", "stepIn"):
            m.pause()
            m.step()
            self.send_response(request)
            self.send_event("stopped", {"reason": "step", "threadId": 1})

        elif command == "continue":
            m.start()
            self.send_response(request, body={"allThreadsContinued": True})

        elif command == "pause":
            m.pause()
            self.send_response(request)
            self.send_event("stopped", {"reason": "pause", "threadId": 1})

        elif command == "uartInput":
            self.provide_uart_input(request.get("arguments", {}).get("data", ""))
            self.send_response(request)

        elif command == "disconnect":
            m.pause()
            self.send_response(request)
            self.running = False

    def _read_memory(self, start, count):
        """Memory as the CPU sees it, without side effects: RAM, cartridge and ROM are read
        directly; I/O addresses (ACIA, VIA, panel) read as 0 instead of being accessed."""
        bus = self.machine.bus
        out = bytearray()
        for a in range(start, start + count):
            if a < 0x2000:
                out.append(bus.ram[a])
            elif a < 0x4000:
                out.append(bus.cart[a - 0x2000])
            elif a >= 0xE000:
                out.append(bus.rom[a - 0xE000])
            else:
                out.append(0)
        return bytes(out)

    # -------------------------------------------------------------- server
    def start(self):
        print(f"WebSocket DAP server listening on ws://{self.host}:{self.port}/debug/")
        try:
            with serve(self._handle_websocket, self.host, self.port) as server:
                server.serve_forever()
        except KeyboardInterrupt:
            pass

    def _handle_websocket(self, websocket):
        # The newest connection becomes the client (events go to it). When a connection ends,
        # only clear the state if it is still the current one: a late clean-up of an earlier
        # connection must not cut off a client that has connected since.
        self.client_socket = websocket
        self.running = True
        try:
            self._read_loop(websocket)
        finally:
            if self.client_socket is websocket:
                self.running = False
                self.client_socket = None

    def _read_loop(self, websocket):
        buffer = ""
        while self.running and self.client_socket is websocket:
            try:
                chunk = websocket.recv()
                if not chunk:
                    break
                buffer += chunk
                while "Content-Length:" in buffer:
                    try:
                        _, rest = buffer.split("Content-Length:", 1)
                        length_str, body_part = rest.split("\r\n\r\n", 1)
                        content_length = int(length_str.strip())
                    except ValueError:
                        break
                    if len(body_part) >= content_length:
                        request = json.loads(body_part[:content_length])
                        buffer = body_part[content_length:]
                        self.handle_request(request)
                    else:
                        break
            except Exception:
                break
