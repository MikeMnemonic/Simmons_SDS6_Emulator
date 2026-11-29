ToDo:-

Auto (Main PCB should pass)


User Tests - Auto

Interrupt: Check for approx 2.5kHz.
Display Test: Columns then Rows, 7 segments, LED's. Abort key to exit.
Switches: All front panel switches should toggle a bit on the display.

[We should have a working main PCB with user IO]

User Test  - Manual - Selected by numeric code on keypad and <Enter> 
00  ADC: Display ADC value (Tempo potentiometer) to 7 segement.
01  Cartridge:
      Write pattern to cart RAM area
      Verify pattern
02  MIDI loopback test.
10  Pulse Outputs: All show a sawtooth wave.
11 - 18  As above but selected channel (LS nibble) only.

JMON - Jeff's Monitor Program
------------------------------

A machine language monitor program for the Apple Replica 1, Apple II,
Ohio Scientific Challenger 1P/Superboard II, Briel Superboard ///, or
MOS Technology KIM-1.

Copyright (C) 2012-2021 by Jeff Tranter <tranter@pobox.com>

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

  http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

Commands:

COPY: C <START> <END> <DEST>

Copy memory from address START through END to DEST. Range can overlap
but start address must be less than or equal to the end address.

DUMP: D <START>

Dump memory in hex and ASCII a screen at a time. Press <Space> to
continue or <Esc> to cancel when prompted.

FILL: F <START> <END> <DATA>...

Fill a range of memory with a hex data pattern. Data pattern can be of
any length up to 127 bytes. Press <Enter> after entering the pattern.

CHECKSUM: K <START> <END>

Calculate a 16-bit checksum of memory from addresses START to END.

CLR SCREEN: L

Clear the screen by printing 24 newlines (or clearing video memory on
the Replica ///).

SCOPE LOOP: P <ADDRESS>

For hardware debugging, loops on reading from an address. Continuously
loops until reset.

SEARCH: S <START> <END> <DATA>...

Search range of memory for a hex data pattern. Data pattern can be of
any length up to 127 bytes. Press <Enter> after entering the pattern.
After a match is found, prompts whether to continue the search.

TEST: T <START> <END>

Test a range of memory. No check that memory is not used by the
running program. Not recommended to test writable EEPROM as it has a
limited number of write cycles.

WRITE: : <ADDRESS> <DATA>...

Write hex data bytes to memory. Enter the start address followed by
data bytes. Starts a new line every multiple of 8 bytes. Press <Esc>
to cancel input.

HELP: ?

Displays a summary of JMON commands.

------------------------------------------------------------------------

Other notes:

JMON will run out of RAM or ROM.

The breakpoint feature may interfere with any other interrupt handlers
that might be installed. It will fail if code writes over the break
handler code (three bytes starting at $0100).

The Fill, Search, and ":" commands accept characters as well as hex
values. Type ' to enter a single character.

Running on a KIM-1 requires a system with at least 9K of additional
RAM.
