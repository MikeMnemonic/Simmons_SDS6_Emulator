import json
import os

from websockets.sync.server import serve

from peripherals import (
    DualSevenSegmentDisplay,
    KeyboardPeripheral,
    LedMatrixDisplay,
    MatrixSwitch,
    NumericKeypad,
    SDS6ControlPanel,
)
from peripherals.midi_monitor import MidiMonitor
from sds6_machine import SDS6Machine


class SDS6DebugServer:
    """SDS6 emulator with a DAP (Debug Adapter Protocol) server over WebSocket.

    The hardware is SDS6Machine (confirmed memory map, IRQ/NMI, VIA, ACIA, panel I/O);
    the control panel views read the panel I/O and press real key codes.
    """

    def __init__(self, host='127.0.0.1', port=4711):
        self.host = host
        self.port = port
        self.client_socket = None
        self.running = False
        self.uart_echo = None               # callback(byte) for a local terminal
        self.midi = MidiMonitor()           # MIDI OUT decoder, shown on the control panel

        self.machine = SDS6Machine(uart_output=self._uart_output)
        self.machine.on_stop = self._on_machine_stop
        panel = self.machine.panel
        self.display = LedMatrixDisplay(panel)
        self.seven_segment = DualSevenSegmentDisplay(panel)
        self.matrix_switch = MatrixSwitch(panel)
        self.keypad = NumericKeypad(panel)
        self.keyboard = KeyboardPeripheral(panel)
        self.uart = self.machine.acia
        self.control_panel = SDS6ControlPanel(
            self.keypad, self.seven_segment, self.display, self.matrix_switch, self.keyboard)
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
        if self.uart_echo:
            self.uart_echo(value)
        self.send_output_event(bytes([value]).decode("latin-1"))

    def provide_uart_input(self, data):
        self.uart.provide_input(data)

    # -------------------------------------------------------------- ROMs
    def load_rom(self, file_path, start_address):
        """Load a 4 KB (U20 / U21) or 8 KB ($E000-$FFFF) image."""
        path = os.path.abspath(file_path)
        if not os.path.exists(path):
            self.send_output_event(f"Error: ROM not found at {path}\n", "stderr")
            return False
        data = open(path, "rb").read()
        if len(data) not in (0x1000, 0x2000) or start_address + len(data) > 0x10000:
            self.send_output_event(f"Error: {file_path} must be 4096 or 8192 bytes.\n", "stderr")
            return False
        self.machine.load_rom(data, start_address)
        self.send_output_event(f"Loaded {os.path.basename(path)} to ${start_address:04X}\n")
        return True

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
            self.send_response(request, body={"supportsConfigurationDoneRequest": True})

        elif command == "launch":
            roms = request.get("arguments", {}).get("roms", [])
            if roms and not all(self.load_rom(r.get("path"), int(r.get("address"), 16)) for r in roms):
                self.send_response(request, success=False, message="DAP ROM payload failed.")
                return
            self.update_reset_vector()
            self.send_response(request)

        elif command == "setBreakpoints":
            # TODO: map source lines with the cc65 .dbg / listing files (placeholder mapping)
            source_bps = request.get("arguments", {}).get("breakpoints", [])
            m.breakpoints.clear()
            verified = []
            for bp in source_bps:
                m.breakpoints.add(0xE000 + bp.get("line") * 2)
                verified.append({"verified": True, "line": bp.get("line")})
            self.send_response(request, body={"breakpoints": verified})

        elif command == "configurationDone":
            self.send_response(request)
            self.send_event("stopped", {"reason": "entry", "threadId": 1})

        elif command == "threads":
            self.send_response(request, body={"threads": [{"id": 1, "name": "SDS6 Main CPU"}]})

        elif command == "stackTrace":
            frames = [{"id": 1, "name": f"PC: ${m.mpu.pc:04X}",
                       "line": (m.mpu.pc - 0xE000) // 2, "column": 0}]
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
            self.send_response(request)
            self.running = False

    # -------------------------------------------------------------- server
    def start(self):
        print(f"WebSocket DAP server listening on ws://{self.host}:{self.port}/debug/")
        try:
            with serve(self._handle_websocket, self.host, self.port) as server:
                server.serve_forever()
        except KeyboardInterrupt:
            pass

    def _handle_websocket(self, websocket):
        self.client_socket = websocket
        self.running = True
        try:
            self._read_loop()
        finally:
            self.running = False
            self.client_socket = None

    def _read_loop(self):
        buffer = ""
        while self.running:
            try:
                chunk = self.client_socket.recv()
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
