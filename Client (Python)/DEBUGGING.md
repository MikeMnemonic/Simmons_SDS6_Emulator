# Debugging SDS6 firmware with the emulator

The emulator contains a debug server that speaks the **Debug Adapter Protocol (DAP)** over a
**WebSocket**. A debug client (the bundled `dap_client.py`, your own script, or an editor
extension) can:

- upload ROM images and reset the machine, or attach to the machine as it runs;
- set breakpoints by **address**, by **label** or by **source line** (cc65 debug info);
- stop, single-step, continue and pause the CPU;
- read the registers, the PC's source line and memory (RAM, cartridge, ROM).

```
 debug client  --- WebSocket ws://HOST:4711/debug/ --->  SDS6_Emulator.py (DAP server)
 (dap_client.py,     DAP JSON, Content-Length framed        CPU thread + Tk front panel
  script, editor)                                            + optional cc65 .dbg
```

---

## 1. Prerequisites

| What | Where |
|---|---|
| Emulator + its virtual environment | `Simmons_SDS6_Emulator/Client (Python)`, `.venv` (py65, websockets) |
| Firmware master source and build | `Simmons_SDS6/trunk/Eprom/Reveng/E52_F44` (`SDS6_E52F54.s`, `tools/build.py`, cc65 in `C:\cc65\bin`) |

All commands below are run from `Client (Python)` unless noted, with
`.venv\Scripts\python` as the Python.

## 2. Build the firmware with debug info

In `E52_F44`:

```
python -I tools/build.py
```

This assembles the source with `ca65 -g` and links it with `ld65 --dbgfile`. Each build gives a
ROM image, a label file and a debug file in `E52_F44/build/`:

| Build | ROM images | Labels | Debug info |
|---|---|---|---|
| FACTORY (= E52/F54 as shipped) | `SDS6_E52F54_factory.bin` (8 KB) | `SDS6_E52F54_factory.lbl` | `SDS6_E52F54_factory.dbg` |
| MOD (MIDI build) | `E52_mod.bin` + `F54_mod.bin` (2 x 4 KB) | `SDS6_E52F54_mod.lbl` | `SDS6_E52F54_mod.dbg` |
| PACKED | `SDS6_E52F54_packed.bin` | `SDS6_E52F54_packed.lbl` | `SDS6_E52F54_packed.dbg` |

**The ROM, the `.lbl` and the `.dbg` must come from the same build.** Addresses differ between
builds (for example `MainLoop` is `$FB14` in FACTORY but `$F9BE` in MOD), and change whenever the
source changes. After every source edit: rebuild, and use the new ROM together with the new
`.dbg`. The emulator's `E52_midi.bin` / `F54_midi.bin` are copies of `E52_mod.bin` / `F54_mod.bin`:

```
copy ..\..\..\..\SVN\Simmons_SDS6\trunk\Eprom\Reveng\E52_F44\build\E52_mod.bin E52_midi.bin
copy ..\..\..\..\SVN\Simmons_SDS6\trunk\Eprom\Reveng\E52_F44\build\F54_mod.bin F54_midi.bin
```

(or upload the images from the client, section 5).

## 3. Start the emulator for debugging

```
.venv\Scripts\python SDS6_Emulator.py E52_midi.bin F54_midi.bin --dbg "<E52_F44>\build\SDS6_E52F54_mod.dbg"
```

| Option | Use when debugging |
|---|---|
| `--dbg FILE` | load the cc65 debug file, so clients can use source line breakpoints and see source lines |
| `--paused` | do not start the CPU: it waits at the reset vector until a client sends `continue` (use it to break early in the reset code) |
| `--port N` | DAP port (default 4711) |
| `--host ADDR` | listen address. Default `127.0.0.1` = this PC only. `0.0.0.0` = other machines may connect (section 7) |
| `--fast` | run flat out instead of real time |
| `--ram ""` | start with cleared memory and do not save it on exit |

The console prints `WebSocket DAP server listening on ws://127.0.0.1:4711/debug/` when the server
is ready. Without `--paused` the firmware runs and the panel works normally until a breakpoint
is hit.

## 4. Debugging with `dap_client.py`

`dap_client.py` is a small command-line client. Each command connects, **attaches** (no ROM load,
no reset), does its job and disconnects without stopping the CPU.

```
.venv\Scripts\python dap_client.py info
.venv\Scripts\python dap_client.py break F9BE
.venv\Scripts\python dap_client.py break MainLoop --lbl "<E52_F44>\build\SDS6_E52F54_mod.lbl"
.venv\Scripts\python dap_client.py break SDS6_E52F54.s:4975
.venv\Scripts\python dap_client.py mem 0060 16
.venv\Scripts\python dap_client.py continue
.venv\Scripts\python dap_client.py pause
```

| Command | Does |
|---|---|
| `info` | PC, source file:line (with debug info), A X Y SP P, cycle / IRQ / NMI counts, code bytes at PC |
| `break ADDR` | breakpoint at a hex address, wait for the hit (`--wait`, default 300 s), show the state |
| `break LABEL --lbl FILE` | the same, address looked up in the ld65 label file |
| `break FILE:LINE` | source line breakpoint (needs `--dbg` on the emulator, or `--dbg FILE` on the client) |
| `mem ADDR [COUNT]` | hex dump of memory |
| `continue` / `pause` | run / stop the CPU (pause also shows the state) |

Options: `--url ws://HOST:PORT/debug/` (default `ws://127.0.0.1:4711/debug/`), `--wait SECONDS`,
`--dbg FILE` (send a debug file with the attach), `--keep` (leave the breakpoint set after the hit;
by default it is removed so that `continue` runs on).

Example session:

```
> python dap_client.py break SDS6_E52F54.s:4974
breakpoint at SDS6_E52F54.s:4975 = 0xF9BE        <- the label line moved to its first instruction
waiting up to 300 s ...                          <- press ABORT on the panel (see section 8)
stopped: breakpoint
PC $F9BE  SDS6_E52F54.s:4975
A=$14   X=$28   Y=$00   SP=$FF   P=$31    cycles 249806292  IRQs 609979  NMIs 9057
code at PC: 20 c0 f8
CPU paused - run 'python dap_client.py continue' to resume
> python dap_client.py mem 0060 7
0060: 55 40 00 10 14 00 00
> python dap_client.py continue
running
```

While the CPU is stopped the front panel does not respond (the firmware is not running).

## 5. The protocol (for your own client or an editor)

### Transport

- URL: `ws://HOST:PORT/debug/`.
- One DAP message per WebSocket text message, framed as in DAP over stdio:
  `Content-Length: <bytes>\r\n\r\n<JSON>`. Requests, responses and events all use this framing.
- One client at a time: a new connection takes over (events go to the newest connection).

### Session flow

```
initialize                                 -> capabilities
launch  {roms, dbg}   or   attach {dbg}    -> launch: load ROMs, reset, CPU stopped at reset
setBreakpoints / setInstructionBreakpoints -> verified breakpoints
configurationDone                          -> event stopped (reason "entry")
continue                                   -> CPU runs ... event stopped (reason "breakpoint")
stackTrace / variables / readMemory        -> inspect
next | continue | pause                    -> step / run / stop
disconnect                                 -> pauses the CPU (close the socket instead to leave it running)
```

Use `launch` to load new firmware and start from reset; use `attach` to debug the machine as it
is (keeps RAM, panel state and the current program).

### Requests

| Request | Arguments | Notes |
|---|---|---|
| `initialize` | `adapterID` | reply: `supportsConfigurationDoneRequest`, `supportsInstructionBreakpoints`, `supportsReadMemoryRequest` |
| `launch` | `roms`: `[{"address": "E000", "data": "<base64>"}, {"address": "F000", "data": ...}]` (or `"path"` instead of `"data"` for a file on the emulator PC); `dbg` (base64) or `dbgFile` (path); `stopOnEntry` (default true) | loads 4 KB or 8 KB images into `$E000-$FFFF`, resets the CPU; `stopOnEntry: false` starts it at once |
| `attach` | `dbg` / `dbgFile` (optional) | no load, no reset |
| `setBreakpoints` | `source: {"path": ".../SDS6_E52F54.s"}`, `breakpoints: [{"line": 4974}]` | replaces the breakpoints of that source file; matched by file **name**; a line without code moves to the next line with code (up to 50 lines). Reply per breakpoint: `verified`, actual `line`, `instructionReference` |
| `setInstructionBreakpoints` | `breakpoints: [{"instructionReference": "0xF9BE", "offset": 0}]` | replaces all address breakpoints (source and address breakpoints are kept separately) |
| `configurationDone` | | sends `stopped` (`entry`) |
| `continue` | `threadId: 1` | run |
| `pause` | `threadId: 1` | stop; event `stopped` (`pause`) |
| `next` / `stepIn` | `threadId: 1` | execute one instruction; event `stopped` (`step`) |
| `threads` | | one thread, id 1 |
| `stackTrace` | `threadId: 1` | one frame: `instructionPointerReference` = PC; `source` + `line` when debug info is loaded |
| `scopes` / `variables` | `variablesReference: 100` | `PC A X Y SP P` (hex), `cycles`, `IRQs`, `NMIs` |
| `readMemory` | `memoryReference: "0x0200"`, `count`, `offset` | base64 `data`; RAM `$0000-$1FFF`, cartridge `$2000-$3FFF`, ROM `$E000-$FFFF`; I/O addresses read as 0 (no side effects) |
| `uartInput` | `data: "text"` | bytes into the 6850 receiver (e.g. for the SDS6MON monitor) |
| `disconnect` | | pauses the CPU, ends the session |

### Events

| Event | Body |
|---|---|
| `stopped` | `reason`: `entry`, `breakpoint`, `step`, `pause` or `exception` (the CPU thread failed; a traceback is printed on the emulator console); `threadId: 1` |
| `output` | log lines (`Loaded ...`, `Reset: PC = ...`, `Debug info: ...`) and every byte the 6850 UART sends (category `console`, one character per byte - MIDI bytes appear as raw characters; the `F0 38 ... F7` wrapper around SDS6MON's terminal text is taken off) |

### Minimal client in Python

```python
import base64, json
from websockets.sync.client import connect

seq = 0
def request(ws, command, arguments=None):
    global seq
    seq += 1
    body = json.dumps({"seq": seq, "type": "request", "command": command, "arguments": arguments or {}})
    ws.send(f"Content-Length: {len(body.encode())}\r\n\r\n{body}")
    while True:                                   # skip events until our response arrives
        msg = json.loads(ws.recv().split("\r\n\r\n", 1)[1])
        if msg["type"] == "response" and msg["request_seq"] == seq:
            return msg

def wait_stopped(ws):
    while True:
        msg = json.loads(ws.recv().split("\r\n\r\n", 1)[1])
        if msg.get("event") == "stopped":
            return msg["body"]

with connect("ws://127.0.0.1:4711/debug/") as ws:
    request(ws, "initialize", {"adapterID": "sds6"})
    request(ws, "attach")
    request(ws, "setInstructionBreakpoints", {"breakpoints": [{"instructionReference": "0xF9BE"}]})
    print(wait_stopped(ws))                       # press ABORT on the panel
    print(request(ws, "stackTrace", {"threadId": 1})["body"]["stackFrames"][0])
    request(ws, "setInstructionBreakpoints", {"breakpoints": []})
    request(ws, "continue", {"threadId": 1})
```

`dap_client.py` and `tests/test_dap.py` are complete examples (the test uploads the ROMs and the
`.dbg`, breaks by address and by source line, steps, runs and pauses).

### Editors

The earlier design attached from VS Code with the `cc65-dbg` extension
(`x65-project.cc65-dbg`, launch type `cc65-dbg`, `"request": "attach"`,
`"address": "ws://localhost:4711/debug/"`). The server now answers `attach`, but that extension
has not been tested with this server - check what it sends before relying on it.

## 6. Finding the right address or line

| You know | Use |
|---|---|
| a routine name | the label file: `findstr /c:".MainLoop" build\SDS6_E52F54_mod.lbl` -> `al 00F9BE .MainLoop`; or `dap_client.py break MainLoop --lbl ...` |
| a line in `SDS6_E52F54.s` | a source line breakpoint (`FILE:LINE`); the label line itself is fine, it moves to the first instruction |
| a factory address (`[FB14]` comments in the source) | only valid for the FACTORY build; in the MOD build look the label up |

Lines inside `.ifdef FACTORY` blocks produce no code in the MOD build, so they cannot hold a
breakpoint there (the breakpoint moves to the next line that has code).

## 7. Remote debugging (another computer)

1. Start the emulator with `--host 0.0.0.0` (and `--dbg` if wanted).
2. Allow the port (default 4711) through Windows Firewall when Windows asks.
3. From the other machine connect to `ws://<emulator-PC-ip>:4711/debug/`, e.g.
   `python dap_client.py info --url ws://192.168.1.20:4711/debug/`.
4. To load firmware built on the client machine, send it with `launch`: the ROM images and the
   `.dbg` as base64 (`roms[].data`, `dbg`) - nothing has to exist on the emulator PC. With
   `attach`, send the `.dbg` (`dap_client.py --dbg FILE`) if the emulator was not started with
   `--dbg`.

There is **no authentication**: anyone who can reach the port can load code and control the
machine. Use `0.0.0.0` only on a trusted network.

## 8. Things to know

- **`MainLoop` is only reached after `GetKey` returns.** `GetKey` waits for a key. A digit, a
  matrix LED / step key or **ABORT** returns to `MainLoop`; menu keys (PLAY, PROG, SHOW, ENTER ...)
  stay in their own key loops until ABORT. To stop "anywhere", use `pause`, or break on `GetKey`
  (called continuously while the firmware waits for a key).
- **Stepping and interrupts:** `next` executes one instruction and then services a pending NMI
  (VIA step timer) or IRQ (2.5 kHz display/key scan). The PC after a step can therefore be the
  first instruction of an interrupt handler.
- **Continuing from a breakpoint** executes the instruction at the PC first, so it does not hit
  the same breakpoint again immediately.
- **A paused CPU freezes the panel**; `continue` (or `dap_client.py continue`) resumes.
- **`disconnect` pauses the CPU.** Close the connection without `disconnect` to leave it running
  (`dap_client.py` does this).
- **Breakpoints stay set** in the emulator after a client goes away. `dap_client.py` removes its
  breakpoint after the hit (unless `--keep`) or on a timeout; your own clients should clear theirs
  (`setBreakpoints` with an empty list, `setInstructionBreakpoints` with `[]`).
- **Source-line breakpoints are replaced per file**: each `setBreakpoints` sends the complete list
  for that source file (DAP convention); address breakpoints are separate and are not affected.
- The ROM in the emulator, the `.dbg` and the `.lbl` must be from the same build (section 2).

## 9. Tests

```
.venv\Scripts\python -m unittest tests.test_dap -v
```

`RemoteDebug` uploads the factory ROMs, breaks at `MainLoop` by address, checks registers and
memory, steps into `GetKey`, runs and pauses. `SourceBreakpoints` uploads the MOD ROMs and its
`.dbg` and breaks on the `MainLoop:` source line, and checks that `attach` does not reset the
machine (skipped when the master source build is not found; set `SDS6_SRC` to its directory).
