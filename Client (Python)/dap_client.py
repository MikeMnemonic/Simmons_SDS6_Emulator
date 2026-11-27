"""Small command-line debug client for the SDS6 emulator's DAP server (see DEBUGGING.md).

  python dap_client.py info                         registers, PC and source line
  python dap_client.py break F9BE                   break at an address (hex), wait, report
  python dap_client.py break MainLoop --lbl FILE    break at a label (ld65 -Ln label file)
  python dap_client.py break SDS6_E52F54.s:4975     break at a source line (needs --dbg on the emulator,
                                                    or --dbg FILE here)
  python dap_client.py continue | pause
  python dap_client.py mem 0060 16                  dump memory (hex address, byte count)

Options: --url ws://HOST:PORT/debug/ (default ws://127.0.0.1:4711/debug/), --wait SECONDS
(break: how long to wait, default 300), --dbg FILE (send a cc65 .dbg with the attach),
--keep (break: leave the breakpoint set after it is hit).

The client attaches to the running machine: it never reloads ROMs or resets the CPU.
After a break the CPU stays paused (the panel freezes) until 'continue'.
"""
import argparse
import base64
import json
import sys
import time

from websockets.sync.client import connect


class Dap:
    """DAP over WebSocket: each message is 'Content-Length: N\\r\\n\\r\\n{json}'."""

    def __init__(self, ws):
        self.ws = ws
        self.seq = 0
        self.events = []

    def _recv(self, timeout):
        raw = self.ws.recv(timeout=timeout)
        return json.loads(raw.split('\r\n\r\n', 1)[1])

    def request(self, command, arguments=None, timeout=10):
        self.seq += 1
        msg = {'seq': self.seq, 'type': 'request', 'command': command}
        if arguments is not None:
            msg['arguments'] = arguments
        body = json.dumps(msg)
        self.ws.send(f'Content-Length: {len(body.encode("utf-8"))}\r\n\r\n{body}')
        end = time.time() + timeout
        while True:
            m = self._recv(max(0.0, end - time.time()))
            if m.get('type') == 'response' and m.get('request_seq') == self.seq:
                if not m.get('success'):
                    raise RuntimeError(f"{command} failed: {m.get('message')}")
                return m.get('body', {})
            self.events.append(m)

    def wait_stopped(self, timeout):
        end = time.time() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e.get('event') == 'stopped':
                    return self.events.pop(i)['body']
            self.events.append(self._recv(max(0.0, end - time.time())))


def show_state(d):
    frame = d.request('stackTrace', {'threadId': 1})['stackFrames'][0]
    regs = {v['name']: v['value'] for v in d.request('variables', {'variablesReference': 100})['variables']}
    where = ''
    if 'source' in frame:
        where = f"  {frame['source']['name']}:{frame['line']}"
    print(f"PC {regs['PC']}{where}")
    print('   '.join(f'{k}={regs[k]}' for k in ('A', 'X', 'Y', 'SP', 'P')),
          f"   cycles {regs['cycles']}  IRQs {regs['IRQs']}  NMIs {regs['NMIs']}")
    pc = int(frame['instructionPointerReference'], 16)
    code = base64.b64decode(d.request('readMemory', {'memoryReference': f'0x{pc:04X}', 'count': 3})['data'])
    print('code at PC:', code.hex(' '))


def label_address(lbl_file, name):
    for line in open(lbl_file):
        parts = line.split()
        if len(parts) >= 3 and parts[2].lstrip('.') == name:
            return int(parts[1], 16)
    raise SystemExit(f'label {name} not found in {lbl_file}')


def main():
    ap = argparse.ArgumentParser(description='SDS6 emulator debug client (DAP over WebSocket)')
    ap.add_argument('command', choices=['info', 'break', 'continue', 'pause', 'mem'])
    ap.add_argument('args', nargs='*')
    ap.add_argument('--url', default='ws://127.0.0.1:4711/debug/')
    ap.add_argument('--wait', type=float, default=300)
    ap.add_argument('--dbg', help='cc65 .dbg file to send with the attach')
    ap.add_argument('--lbl', help='ld65 label file (-Ln) to look up label names')
    ap.add_argument('--keep', action='store_true', help='leave the breakpoint set after the break')
    a = ap.parse_args()

    with connect(a.url) as ws:
        d = Dap(ws)
        d.request('initialize', {'adapterID': 'sds6'})
        attach = {}
        if a.dbg:
            with open(a.dbg, 'rb') as f:
                attach['dbg'] = base64.b64encode(f.read()).decode('ascii')
        d.request('attach', attach)

        if a.command == 'info':
            show_state(d)

        elif a.command == 'continue':
            d.request('continue', {'threadId': 1})
            print('running')

        elif a.command == 'pause':
            d.request('pause', {'threadId': 1})
            show_state(d)

        elif a.command == 'mem':
            addr = int(a.args[0], 16)
            count = int(a.args[1]) if len(a.args) > 1 else 16
            data = base64.b64decode(d.request('readMemory', {'memoryReference': f'0x{addr:04X}',
                                                             'count': count})['data'])
            for i in range(0, len(data), 16):
                print(f'{addr + i:04X}: ' + ' '.join(f'{b:02X}' for b in data[i:i + 16]))

        elif a.command == 'break':
            if not a.args:
                raise SystemExit('break needs an address, a label (with --lbl) or file:line')
            target = a.args[0]
            if ':' in target:                                   # source line
                src, line = target.rsplit(':', 1)
                bp = d.request('setBreakpoints', {'source': {'name': src, 'path': src},
                                                  'breakpoints': [{'line': int(line)}]})['breakpoints'][0]
                if not bp.get('verified'):
                    raise SystemExit(f"breakpoint not set: {bp.get('message')}")
                print(f"breakpoint at {src}:{bp['line']} = {bp['instructionReference']}")
                clear = ('setBreakpoints', {'source': {'name': src, 'path': src}, 'breakpoints': []})
            else:
                addr = label_address(a.lbl, target) if a.lbl and not all(
                    c in '0123456789abcdefABCDEF$x' for c in target) else int(target.lstrip('$'), 16)
                bp = d.request('setInstructionBreakpoints',
                               {'breakpoints': [{'instructionReference': f'0x{addr:04X}'}]})['breakpoints'][0]
                print(f"breakpoint at {bp['instructionReference']}")
                clear = ('setInstructionBreakpoints', {'breakpoints': []})
            print(f'waiting up to {a.wait:.0f} s ...', flush=True)
            try:
                stop = d.wait_stopped(a.wait)
            except TimeoutError:
                d.request(*clear)
                raise SystemExit('no break (breakpoint removed, CPU still running)')
            print('stopped:', stop.get('reason'))
            show_state(d)
            if not a.keep:
                d.request(*clear)
            print("CPU paused - run 'python dap_client.py continue' to resume")
        # no 'disconnect': it would pause the CPU; closing the socket leaves it as it is


if __name__ == '__main__':
    main()
