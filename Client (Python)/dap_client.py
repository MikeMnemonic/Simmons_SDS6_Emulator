"""Small command-line debug client for the SDS6 emulator's DAP server (see DEBUGGING.md).

  python dap_client.py info                         registers, PC and source line
  python dap_client.py break F9BE                   break at an address (hex), wait, report
  python dap_client.py break MainLoop --lbl FILE    break at a label (ld65 -Ln label file)
  python dap_client.py break SDS6_E52F54.s:4975     break at a source line (needs --dbg on the emulator,
                                                    or --dbg FILE here)
  python dap_client.py continue | pause
  python dap_client.py mem 0060 16                  dump memory (hex address, byte count)
  python dap_client.py send "N01"                   type into the 6850 UART (+ CR) and print the reply
                                                    (e.g. the SDS6MON monitor; --wait = seconds to listen, default 2)
  python dap_client.py loadsyx demo/sds6_demo.syx   SysEx load (MIDIEXT firmware, sequencer stopped): announce;
                                                    the display prompts 0, 1, 2: answer with PATTERN, SEQ, SONG
                                                    (as for a cartridge load); the dump is sent on "ready";
                                                    then RESET after "AC" (--wait = seconds for the keys, default 60)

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

SX_HDR = bytes([0xF0, 0x7D, 0x53])     # MIDIEXT SysEx: non-commercial ID, device 'S'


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
    ap.add_argument('command', choices=['info', 'break', 'continue', 'pause', 'mem', 'send', 'loadsyx'])
    ap.add_argument('args', nargs='*')
    ap.add_argument('--url', default='ws://127.0.0.1:4711/debug/')
    ap.add_argument('--wait', type=float, default=None)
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

        elif a.command == 'send':
            # '\e' in the text = ESC (e.g. to leave an SDS6MON test); CR is added unless it ends with ESC
            text = ' '.join(a.args).replace(chr(92) + 'e', chr(27))
            d.request('uartInput', {'data': text if text.endswith(chr(27)) else text + chr(13)})
            out, end = [], time.time() + (a.wait if a.wait is not None else 2.0)
            while time.time() < end:
                try:
                    d.events.append(d._recv(max(0.05, end - time.time())))
                except TimeoutError:
                    break
            for e in d.events:
                if e.get('event') == 'output' and e['body'].get('category') == 'console':
                    out.append(e['body']['output'])
            text_out = ''.join(out).replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10))
            print(text_out)

        elif a.command == 'loadsyx':
            if not a.args:
                raise SystemExit('loadsyx needs a .syx file')
            dump = open(a.args[0], 'rb').read()
            if not dump.startswith(SX_HDR + b'\x02') or dump[-1] != 0xF7:
                raise SystemExit(f'{a.args[0]} is not an SDS6 dump (F0 7D 53 02 ... F7)')
            d.request('uartInput', {'data': (SX_HDR + b'\x04\xF7').decode('latin-1')})   # load announce
            print('announced - answer the 0 / 1 / 2 prompts with PATTERN, SEQ, SONG ...', flush=True)
            rx, end = '', time.time() + (a.wait if a.wait is not None else 60.0)
            ready = (SX_HDR + b'\x03\xF7').decode('latin-1')
            while ready not in rx:
                try:
                    e = d._recv(max(0.05, end - time.time()))
                except TimeoutError:
                    raise SystemExit('no "ready" from the SDS6 (stopped? PATTERN SEQ SONG pressed at the prompts?)')
                if e.get('event') == 'output' and e['body'].get('category') == 'console':
                    rx += e['body']['output']
            d.request('uartInput', {'data': dump.decode('latin-1')})
            secs = len(dump) * 320 / 1e6
            print(f'ready - sending {len(dump)} bytes (about {secs:.1f} s of MIDI) ...', flush=True)
            time.sleep(secs + 0.5)
            print('done - the display should show AC (ok) or EF (failed); then press RESET')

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
            wait = a.wait if a.wait is not None else 300
            print(f'waiting up to {wait:.0f} s ...', flush=True)
            try:
                stop = d.wait_stopped(wait)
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
