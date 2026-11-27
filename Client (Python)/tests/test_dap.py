"""Remote debugging over the DAP WebSocket server: upload ROMs, break, inspect, step, run.

Starts SDS6DebugServer on a free local port and talks to it as a remote client would
(DAP messages framed with Content-Length, one per WebSocket message).
"""
import base64
import json
import os
import socket
import sys
import time
import unittest
from threading import Thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from websockets.sync.client import connect     # noqa: E402
from dap_server import SDS6DebugServer          # noqa: E402

MAIN_LOOP = 0xFB14          # factory E52/F54: MainLoop (jsr GetKey)


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class DapClient:
    def __init__(self, ws):
        self.ws = ws
        self.seq = 0
        self.events = []

    def _recv(self, timeout):
        raw = self.ws.recv(timeout=timeout)
        header, body = raw.split('\r\n\r\n', 1)
        length = int(header.split(':', 1)[1])
        assert len(body.encode('utf-8')) == length
        return json.loads(body)

    def request(self, command, arguments=None, timeout=10):
        self.seq += 1
        msg = {'seq': self.seq, 'type': 'request', 'command': command}
        if arguments is not None:
            msg['arguments'] = arguments
        body = json.dumps(msg)
        self.ws.send(f'Content-Length: {len(body.encode("utf-8"))}\r\n\r\n{body}')
        end = time.time() + timeout
        while time.time() < end:
            m = self._recv(end - time.time())
            if m['type'] == 'response' and m['request_seq'] == self.seq:
                return m
            self.events.append(m)
        raise TimeoutError(command)

    def wait_event(self, name, timeout=10, **match):
        end = time.time() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e.get('event') == name and all(e.get('body', {}).get(k) == v for k, v in match.items()):
                    return self.events.pop(i)
            remaining = end - time.time()
            if remaining <= 0:
                raise TimeoutError(f'event {name} {match}')
            self.events.append(self._recv(remaining))


SERVER = None
PORT = None


def setUpModule():
    global SERVER, PORT
    PORT = free_port()
    SERVER = SDS6DebugServer(port=PORT)
    Thread(target=SERVER.start, daemon=True).start()
    for _ in range(50):                           # wait for the listener
        try:
            with socket.create_connection(('127.0.0.1', PORT), timeout=0.2):
                break
        except OSError:
            time.sleep(0.1)


def tearDownModule():
    SERVER.machine.shutdown()


class RemoteDebug(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = PORT
        cls.server = SERVER

    def test_upload_break_inspect_step_run(self):
        with connect(f'ws://127.0.0.1:{self.port}/debug/') as ws:
            c = DapClient(ws)
            r = c.request('initialize', {'adapterID': 'sds6'})
            self.assertTrue(r['success'])
            self.assertTrue(r['body']['supportsInstructionBreakpoints'])

            # 1. upload the ROM images (no files on the server side)
            images = {}
            for name in ('E52.bin', 'F54.bin'):
                with open(os.path.join(ROOT, name), 'rb') as f:
                    images[name] = f.read()
            roms = [{'address': 'E000', 'data': base64.b64encode(images['E52.bin']).decode('ascii')},
                    {'address': 'F000', 'data': base64.b64encode(images['F54.bin']).decode('ascii')}]
            r = c.request('launch', {'roms': roms})
            self.assertTrue(r['success'], r)
            loaded = [e['body']['output'] for e in c.events if e.get('event') == 'output']
            self.assertTrue(any('uploaded ROM (4096 bytes) to $E000' in o for o in loaded), loaded)
            self.assertEqual(bytes(self.server.machine.bus.rom), images['E52.bin'] + images['F54.bin'])

            # 2. breakpoint at MainLoop, run
            r = c.request('setInstructionBreakpoints',
                          {'breakpoints': [{'instructionReference': f'0x{MAIN_LOOP:04X}'}]})
            self.assertEqual(r['body']['breakpoints'][0], {'verified': True, 'instructionReference': '0xFB14'})
            c.request('configurationDone')
            c.wait_event('stopped', reason='entry')
            c.request('continue')
            c.wait_event('stopped', reason='breakpoint', timeout=15)

            # 3. inspect: PC, registers, memory
            frame = c.request('stackTrace', {'threadId': 1})['body']['stackFrames'][0]
            self.assertEqual(frame['instructionPointerReference'], '0xFB14')
            regs = {v['name']: v['value'] for v in c.request('variables', {'variablesReference': 100})['body']['variables']}
            self.assertEqual(regs['PC'], '$FB14')
            code = base64.b64decode(c.request('readMemory', {'memoryReference': '0xFB14', 'count': 3})['body']['data'])
            self.assertEqual(code[0], 0x20)                        # jsr GetKey
            getkey = code[1] | code[2] << 8
            ram = base64.b64decode(c.request('readMemory', {'memoryReference': '0x0060', 'count': 5})['body']['data'])
            self.assertEqual(ram[0], 0x55)                         # LEDBuffer: switch-on greens

            # 4. single step into GetKey
            c.request('next', {'threadId': 1})
            c.wait_event('stopped', reason='step')
            frame = c.request('stackTrace', {'threadId': 1})['body']['stackFrames'][0]
            self.assertEqual(int(frame['instructionPointerReference'], 16), getkey)

            # 5. clear breakpoints, run, pause
            c.request('setInstructionBreakpoints', {'breakpoints': []})
            c.request('continue')
            time.sleep(0.5)
            self.assertTrue(self.server.machine.running)
            c.request('pause', {'threadId': 1})
            c.wait_event('stopped', reason='pause')
            self.assertFalse(self.server.machine.running)
            r = c.request('disconnect')
            self.assertTrue(r['success'])


SRC_DIR = os.environ.get('SDS6_SRC', r'C:\Projects\Sandboxes\SVN\Simmons_SDS6\trunk\Eprom\Reveng\E52_F44')
SRC = os.path.join(SRC_DIR, 'SDS6_E52F54.s')
DBG = os.path.join(SRC_DIR, 'build', 'SDS6_E52F54_mod.dbg')


@unittest.skipUnless(os.path.exists(DBG) and os.path.exists(SRC), 'master source / MOD build .dbg not found')
class SourceBreakpoints(unittest.TestCase):
    """Source line breakpoints through the cc65 .dbg (uploaded like the ROMs)."""

    def test_line_breakpoint_at_mainloop(self):
        with open(SRC) as f:
            label_line = next(i for i, l in enumerate(f, 1) if l.startswith('MainLoop:'))
        images = {}
        for name in ('E52_mod.bin', 'F54_mod.bin'):
            with open(os.path.join(SRC_DIR, 'build', name), 'rb') as f:
                images[name] = f.read()
        with open(DBG, 'rb') as f:
            dbg = base64.b64encode(f.read()).decode('ascii')
        with connect(f'ws://127.0.0.1:{PORT}/debug/') as ws:
            c = DapClient(ws)
            c.request('initialize', {'adapterID': 'sds6'})
            r = c.request('launch', {'dbg': dbg, 'roms': [
                {'address': 'E000', 'data': base64.b64encode(images['E52_mod.bin']).decode('ascii')},
                {'address': 'F000', 'data': base64.b64encode(images['F54_mod.bin']).decode('ascii')}]})
            self.assertTrue(r['success'], r)
            # a client path in another directory: matched by file name
            source = {'name': 'SDS6_E52F54.s', 'path': '/elsewhere/SDS6_E52F54.s'}
            r = c.request('setBreakpoints', {'source': source,
                                             'breakpoints': [{'line': label_line}, {'line': 1}]})
            bp, none = r['body']['breakpoints']
            self.assertTrue(bp['verified'])
            self.assertEqual(bp['line'], label_line + 1)          # label line -> its jsr GetKey
            self.assertTrue(none['verified'] is False or none['line'] > 1)
            c.request('configurationDone')
            c.wait_event('stopped', reason='entry')
            c.request('continue')
            try:
                c.wait_event('stopped', reason='breakpoint', timeout=15)
            except TimeoutError:
                m = SERVER.machine
                self.fail(f"no break: PC=${m.mpu.pc:04X} running={m.running} bps={sorted(hex(a) for a in m.breakpoints)} "
                          f"client={'set' if SERVER.client_socket else 'None'} events={[e.get('event') for e in c.events][-5:]}")
            frame = c.request('stackTrace', {'threadId': 1})['body']['stackFrames'][0]
            self.assertEqual(frame['instructionPointerReference'], bp['instructionReference'])
            self.assertEqual(frame['line'], label_line + 1)
            self.assertEqual(frame['source']['name'], 'SDS6_E52F54.s')
            # clearing the source breakpoints removes them from the machine
            c.request('setBreakpoints', {'source': source, 'breakpoints': []})
            self.assertEqual(SERVER.machine.breakpoints, set())
            c.request('disconnect')

    def test_attach_does_not_reset(self):
        m = SERVER.machine
        m.start()
        time.sleep(0.3)
        cycles = m.mpu.processorCycles
        with connect(f'ws://127.0.0.1:{PORT}/debug/') as ws:
            c = DapClient(ws)
            c.request('initialize', {'adapterID': 'sds6'})
            r = c.request('attach', {'dbgFile': DBG})
            self.assertTrue(r['success'])
            self.assertGreaterEqual(m.mpu.processorCycles, cycles)     # still running, not reset
            self.assertTrue(m.running)
        m.pause()


if __name__ == '__main__':
    unittest.main(verbosity=2)
