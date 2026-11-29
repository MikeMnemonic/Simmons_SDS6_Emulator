; JMON - 6502 Monitor Program
; Copyright (C) 2012-2024 by Jeff Tranter <tranter@pobox.com>
;
; SDS6MON - 6502 Monitor Program for Simmons SDS-6
; Copyright (C) 2026 by Michael Walden <mike@playatari.com>
;
; Licensed under the Apache License, Version 2.0 (the "License");
; you may not use this file except in compliance with the License.
; You may obtain a copy of the License at
;
;   http://www.apache.org/licenses/LICENSE-2.0
;
; Unless required by applicable law or agreed to in writing, software
; distributed under the License is distributed on an "AS IS" BASIS,
; WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
; See the License for the specific language governing permissions and
; limitations under the License.
;
; Revision History
; Version Date         Comments
; 01/01/2026           Simmons SDS6 monitor derivitive

DEBUG = 1

.ifdef DEBUG   
putc := $e001
getc := $e004
.endif

.include "inc/macro.inc"
.include "inc/acia.inc"
;.include "inc/delay.inc"
.include "inc/via.inc"
.include "inc/memtest4.inc"
.include "inc/display.inc"

; Constants
CR            = $0D             ; Carriage Return
LF            = $0A             ; Line Feed
SP            = ' '             ; Space
ESC           = $1B             ; Escape
NUL           = $00             ; Null
DEL           = $7F             ; Delete
BS            = $08             ; Backspace
BYTESPERLINE  = 16

Zero          = $00             ; Constant zero.

; Memory Map
__ACIA_BASE__= $A000            ; The 6850 Asynchronous Communications Interface Adapter
__VIA_BASE__ = $1234            ; The 6522 Parallel Interface Adapter
 
RAMBASE       = $0000           ; 8kB RAM
RAMTOP        = $1FFF
MpuRamPages   = (RAMTOP >> 8)+1; 32 pages = 8k MPU RAM.

; Cartridge RAM
CART_E_BASE   = $E000           ; 4kB EPROM
CART_E_TOP    = $EFFF
CART_F_BASE   = $F000           ; 4kB EPROM
CART_F_TOP    = $FFFF

; EPROM
EPROM_E_BASE  = $E000           ; 4kB EPROM
EPROM_E_TOP   = $EFFF
EPROM_F_BASE  = $F000           ; 4kB EPROM
EPROM_F_TOP   = $FFFF

__DISPLAY_BASE__ = $8000
RSCOUNT       = $1234
ANALOGUE      = $1234
EXTRAMBASE    = $1234           ; External RAM (Cartridge)  
EXTRAMTOP     = $1234
  
ACIA_CLK      = 500000
BAUDRATE      = ACIA_CLK / 16   ; Baud = ACIA_CLK / 16 = 31250 (MIDI baud rate)

.segment "ZEROPAGE"

; Page Zero locations (Self-Test)
StartAddr:    .res 2            ; Start address
EndAddr:      .res 2            ; End address
DestAddr:     .res 2            ; Destination address
GenPtr:       .res 2            ; General use pointer.
Parameters:   .res 1            ; User command parameter masks.
Temp1:        .res 2            ; Temp variable
Temp2:        .res 2            ; Temp variable
BadRamPage:   .res 1            ; Contains memory page that failed the RAM test.

.segment "DATA"
; Non page zero RAM locations

InBufferLen = $80

IN:           .res InBufferLen + 1  ; Char buffer (first byte is length)
T2:           .res 1            ; Temp variable 2
RETOK:        .res 1            ; Sets whether <Return> key is accepted in some input routines
CHAROK:       .res 1            ; Set to 1 if okay to enter characters prefixed by '
CHARMODE:     .res 1            ; Set if currently entering in character (ASCII) mode
XSAV2:        .res 1            ; Saved registers
YSAV2:        .res 1
ASAV2:        .res 1
Temp3:        .res 1            ; Temporary value

.segment "CODE"

NMIHandler:
        RTI

; SDS6MON Entry point
Restart:SEI                     ; set interrupt disable
        LDX     #$7F            ; initialize stack pointer to $017F
        TXS
        CLD                     ; clear decimal mode
        ;
        ; Clear the RAM
        ;
ClearRAM:
        LDXYI   $0002           ; Start at RAM page 2
        STXY    StartAddr
        LDX     #$00
ClearRamLoop:
        LDA     #0
        STA     (StartAddr, X)
        INC     StartAddr
        BNE     ClearRamLoop    ; No page carry yet?
        INC     StartAddr + 1
        LDA     StartAddr + 1
        CMP     #MpuRamPages    ; Have all RAM address been cleared?        
        BNE     ClearRamLoop    ; If not, branch to check next address
        ;
        ; Start RAM test
        ;
        LDXYI   $0002           ; Start at RAM address 2
        STXY    StartAddr
        STY     VIA_PORTB       ; Write memory page to PIA

Page0TestLoop: 
        LDX     #0              ; Must be zero
        LDA     (StartAddr, X)  ; RAM address to check should always start out as 0
        BNE     RamFail         ; If not, branch to failure
        LDA     #$01            ; Load a single bit per RAM

Page0ByteTest:
        STA     (StartAddr, X)  ; Store the bit pattern in RAM
        TAY                     ; Read the value back out of RAM
        EOR     (StartAddr, X)  ; Compare it with itself
        BNE     RamFail         ; Is the value the same? If not, branch to failure
 
        TYA                     ; Rotate the bit pattern in the RAM
        ASL                     ; Reg.A <<= 1
        BCC     Page0ByteTest   ; More bits to test at this address? If so, branch

        INC     StartAddr       ; Done testing that RAM address.
        BNE     Page0TestLoop   ; More addresses in Page 0 to test? If so, branch
        ;
        ; Page 0 RAM is OK
        ;
        ; Now test the Page 1 (Stack) RAM in 2 halves
        ; Upper half ($0180-$01FF)
        ;
        LDXYI   $0180
        STXY    StartAddr
        ;
        STY     VIA_PORTB       ; Write memory page to PIA
        ;
        LDXYI   $01FF
        STXY    EndAddr
        JSR     MemoryTest      ; Test lower half of page 1
        BCS     RamFail
        ;
        ; Reposition stack
        ;
        LDX     #$FF            ; initialize stack pointer to $01FF
        TXS         
        ;
        ; Lower half ($0100-$017F)
        ;
        LDXYI   $0100
        STXY    StartAddr
        ;
        STY     VIA_PORTB       ; Write memory page to PIA
        ;
        LDXYI   $017F
        STXY    EndAddr
        JSR     MemoryTest     ; Test lower half of page 1
        BCS     RamFail

        ; ZPage RAM is OK so safe to start display interrupt
        ; Enable the display multiplexer
        CLI                     ; clear interrupt disable

        ; Initialize VIA & ACIA
        JSR     setup_via       ; Setup the PIO on the 6522 VIA
        JSR     setup_acia      ; Initialize 6850 ACIA
 
        LDXYI   $0200           ; Start at RAM page 0.
        STXY    StartAddr

        STY     VIA_PORTB       ; Write memory page to PIA
        TYA
        JSR     DisplaySevenSegs; Display RAM page MSB being tested

        LDXYI   $02FF
        STXY    EndAddr

MemPageLoop:
        LDA     StartAddr + 1
        STA     VIA_PORTB       ; Write memory page to PIA
        ;
        JSR     MemoryTest      ; Test all RAM pages.
        BCS     RamFail

        INC     StartAddr + 1   ; Increment to the next page.
        DEC     EndAddr         ; MSB already incremented. Just need 0xFF in the LSB
        CMP     #>RAMTOP + 1
        BNE     MemPageLoop     ; Have all RAM pages been checked? If not, branch to check next page.
        BEQ     RamOK           ; RAM test passed.
RamFail:
        LDA     StartAddr + 1
        STY     VIA_PORTB       ; Write memory page to PIA
BadRamSpinLock:
        BPL     BadRamSpinLock  ; Self test released. Spin lock.

RamOK:  STY     VIA_PORTB       ; Write memory page to PIA
        TYA
        JSR     DisplaySevenSegs; Display RAM page MSB being tested

; Setup the command interpreter        
        LDA     #0
        STA     RETOK           ; Don't accept <Return> by default
        STA     CHAROK          ; Don't accept character input by default
        STA     CHARMODE        ; Not currently in char input mode
        JSR     ClearScreen

; Display Welcome message
        LDXYI   WelcomeMessage
        JSR     PrintString

MainLoop:
        ; Y = column (0-31)
        ; X = row (0-7)
        LDX     #$00
        LDY     #$00
        JSR     PixelSet

; Display prompt
        JSR     Imprint
        .asciiz "> "

; Get first character of command
        JSR     WaitChar

; Call option picker to run appropriate command
        JSR     OPICK
        JMP     MainLoop

; Invalid command
Invalid:JSR     Imprint
        .byte   "Invalid command. Type '?' for help", CR, 0
        RTS

; Display help
Help:   LDXYI   WelcomeMessage
        JSR     PrintString

        LDXYI   HelpString
        JMP     PrintString     ; Return via caller

; Copy Memory
Copy:   JSR     PrintCR
        JSR     RequireStartNotAfterEnd
        BCC     @okay1
        RTS

; Separate copy up and down routines to handle avoid overlapping memory

@okay1: LDA     StartAddr + 1
        CMP     DestAddr + 1
        BCC     @okayDown       ; copy up
        BNE     @okayUp         ; copy down
        LDA     StartAddr
        CMP     DestAddr
        BCC     @okayDown       ; copy up
@okayUp:LDY     #0
@copyUp:LDA     (StartAddr),Y   ; copy from source
        STA     (DestAddr),Y    ; to destination
        LDA     StartAddr + 1   ; reached end yet?
        CMP     EndAddr + 1
        BNE     @NotDone1
        LDA     StartAddr
        CMP     EndAddr
        BNE     @NotDone1
        RTS                     ; done
@NotDone1:
        INC16   StartAddr
        INC16   DestAddr
        JMP     @copyUp
@okayDown:
        LDA     EndAddr         ; Calculate length = End - Start
        SEC     
        SBC     StartAddr
        STA     Temp1
        LDA     EndAddr + 1
        SBC     StartAddr + 1
        STA     T2
        LDA     DestAddr        ; add length to Destination
        CLC     
        ADC     Temp1
        STA     DestAddr
        LDA     DestAddr + 1
        ADC     T2
        STA     DestAddr + 1
        LDY     #0
@copyDown:
        LDA     (EndAddr),Y     ; copy from source
        STA     (DestAddr),Y    ; to destination
        LDA     EndAddr + 1     ; reached end yet?
        CMP     StartAddr + 1
        BNE     @NotDone
        LDA     EndAddr
        CMP     StartAddr
        BNE     @NotDone
        RTS                     ; done
@NotDone:
        DEC16 EndAddr           ; decrement end address
        DEC16 DestAddr          ; decrement destination address
        JMP @copyDown

; Dump Memory
; echo 'D' and space, wait for start address
Dump:   LDA     StartAddr
        AND     #$F0            ; Round LSB of address down to nearest 16-byte boundary
        STA     StartAddr
@line:  JSR     PrintCR
        LDX     #0
@loop:  JSR     DumpLine        ; display line of output
        ADD16_8 StartAddr, #BYTESPERLINE
        INX
        CPX     #23             ; display 23 lines
        BNE     @loop
        JSR     PromptToContinue
        BCC     @line
        RTS

; Test Memory
Test:   JSR     PrintCR
        JSR     Imprint
        .asciiz "Testing memory from $"
        LDXY    StartAddr
        JSR     PrintAddress
        JSR     Imprint
        .asciiz " to $"
        LDXY    EndAddr
        JSR     PrintAddress

        JSR     Imprint
        .byte   CR,"Press any key to stop", CR, 0
        
        JMP     MemoryTestLoop

; Memory fill command
Fill:   LDA     IN              ; If length of pattern is zero, return
        BNE     @lenokay
        RTS     
@lenokay:
        JSR     RequireStartNotAfterEnd
        BCC     @fill
        RTS     
@fill:  LDY     #0
        LDX     #0              ; Index into fill pattern
@dofill:LDA     IN+1, X         ; Get next byte of fill pattern
        STA     (StartAddr),Y   ; store data (first byte)
        CMP16   StartAddr, EndAddr ; reached end yet?
        BNE     @NotDone
        RTS                     ; done
@NotDone:
        INC16   StartAddr       ; increment address
        INX                     ; increment index into pattern
        CPX     IN              ; end of pattern reached?
        BNE     @dofill         ; if not, go back
        LDX     #0              ; Otherwise go back to start of pattern
        JMP     @dofill

; Memory read command.
; Format:
; < <addr_16> <length_8> <Enter> or <Esc>
; eg:
; < A000 01
Read:   LDA     DestAddr        ; Get length
        BEQ     @end
        JSR     PrintCR
        LDY     #0
@loop:
        LDA     (StartAddr),Y   ; read data to address
        INY     
        JSR     PrintByte
        JSR     PrintSpace
        DEC     DestAddr
        BNE     @loop
@end:   JMP     PrintCR

; Memory write command.
; Format:
; > <addr> <bb> <bb> ... <Enter> or <Esc> (up to 255 chars)
; eg:
; : A000 12 34 56 78
Write:  LDA     #1
        STA     CHAROK          ; Set flag to accept character input
        STA     RETOK           ; Set flag to accept <Return> key
writeLoop:
        JSR     PrintSpace      ; Echo space
        JSR     GetByte         ; Get data byte (ESC will exit)
        BCC     GoodByte        ; If valid byte, write it
        RTS                     ; Otherwise exit
GoodByte:
        LDY     #0
        STA     (StartAddr),Y   ; Write data to address
        CMP     (StartAddr),Y
        BEQ     Okay
        JSR     Imprint         ; Display message that same data not written back
        .asciiz " Read: "
        LDY     #0
        LDA     (StartAddr),Y
        JSR     PrintByte
        JSR     PrintSpace
Okay:   INC16   StartAddr
        LDA     #BYTESPERLINE-1 ; Is address a multiple of 8/4?
        BIT     StartAddr
        BNE     writeLoop       ; If not, keep getting data
        JSR     PrintCR         ; Otherwise start new line
        LDX     StartAddr
        LDY     StartAddr + 1
        JSR     PrintAddress    ; Display current address
        JMP     writeLoop       ; Input more data

; Scope loop command for hardware debugging,
; Loops on reading from an address or ..
; Loops on writing a pattern of bytes to an address.
; Continuously loops until key pressed
; SCOPE LOOP: P <ADDRESS> <R/W> [<data for write>]
ScopeLoop:
        LDA     Temp2           ; Get 'R' or 'W'
        JSR     ToUpper
        CMP     #'R'
        BEQ     @Read
        CMP     #'W'
        BEQ     @Write
        RTS

@Read:  JSR     PrintCR
        LDY     #$00
        CLV
@ReadLoop:
        LDA     (StartAddr),Y   ; Read from address
        JSR     GetChar
        BEQ     @ReadLoop       ; Repeat forever
        RTS

@Write: JSR     PrintSpace      ; print space
        JSR     GetHexBytes     ; Get data bytes (char mode enabled)
        LDA     IN              ; If length of pattern is zero, return
        BNE     @lenokay
@end:   RTS     
@lenokay:
        LDY     #0
        LDX     #0              ; Index into fill pattern
@WriteLoop:
        LDA     IN+1, X         ; Get next byte of fill pattern
        STA     (StartAddr),Y   ; store data (first byte)
        JSR     GetChar
        BNE     @end            ; Exit on key press
        INX                     ; increment index into pattern
        CPX     IN              ; end of pattern reached?
        BNE     @WriteLoop      ; if not, go back
        LDX     #0              ; Otherwise go back to start of pattern
        JMP     @WriteLoop

; Checksum command. Sum memory bytes in a range and show 16-bit result.
; Format: K <start> <end>
; e.g.
; K C100 C1FF 1234
Checksum:
        JSR     PrintCR
        JSR     RequireStartNotAfterEnd
        BCC     @okay1
        RTS
@okay1: LDA     #0              ; Initialize checksum to zero
        STA     DestAddr
        STA     DestAddr + 1
        TAY
@CalcSum:
        LDA     (StartAddr),Y   ; read a byte
        CLC     
        ADC     DestAddr        ; add to sum
        STA     DestAddr
        BCC     @NoCarry1
        INC     DestAddr + 1    ; add carry to upper byte of sum
@NoCarry1:
        CMP16   StartAddr, EndAddr ; reached end yet?
        BNE     @NotDone
        LDX     DestAddr        ; Get checksum value
        LDY     DestAddr + 1
        JSR     PrintAddress    ; Print it
        JMP     PrintCR         ; Exit via PrintCR
@NotDone:
        INC16   StartAddr       ; increment start address
        JMP     @CalcSum

; Read character corresponding to hex number ('0'-'9','A'-'F').
; If valid, return binary value in A and carry bit clear.
; If not valid, return with carry bit set.
getHexChar:
        JSR     WaitChar        ; Read character
        CMP     #'0'            ; Error if < '0'
        BMI     error1
        CMP     #'9' + 1        ; Valid if <= '9'
        BMI     number1
        CMP     #'F' + 1        ; Error if > 'F'
        BPL     error1
        CMP     #'A'            ; Error if < 'A'
        BMI     error1
        SEC
        SBC     #'A'- 10        ; Value is character-('A'-10)
        JMP     good1
number1:SEC
        SBC     #'0'            ; Value is character-'0'
        JMP     good1
error1: SEC                     ; Set carry to indicate error
        RTS                     ; Return
good1:  CLC                     ; Clear carry to indicate valid
        RTS                     ; Return

; Read two characters corresponding to 8-bit hex number.
; If valid, return binary value in A and carry bit clear.
; If not valid, return with carry bit set.
getHexByte:
        JSR     getHexChar      ; Get high nybble
        BCS     @bad            ; Branch if invalid
        ASL                     ; Shift return value left to upper nybble
        ASL
        ASL
        ASL
        STA     Temp3           ; Save value
        JSR     getHexChar      ; Get low nybble
        BCS     @bad            ; Branch if invalid
        ORA     Temp3           ; Add (OR) return value to previous value
@bad:   RTS                     ; Return with carry clear

; Read four characters corresponding to 16-bit hex address.
; If valid, return binary value in X (low) and Y (high) and carry bit clear.
; If not valid, return with carry bit set.
getHexAddress:
        JSR     getHexByte      ; Get high order byte
        BCS     @bad            ; Branch if invalid
        TAY                     ; Save value in Y
        JSR     getHexByte      ; Get low order byte
        BCS     @bad            ; Branch if invalid (Carry set)
        TAX                     ; Save value in X
@bad:   RTS

; -------------------- Utility Functions --------------------

; Generate one line of output for the dump command.
; Apple 1 format:         AAAA DD DD DD DD DD DD DD DD ........
; Superboard /// format:  AAAA DD DD DD DD .....
; Displays 8 (4 for OSI) bytes of memory
; Starting address in SL,SH.
; Registers changed: None
DumpLine:
        PUSH_AXY                ; Push A, X, Y onto stac
        LDX     StartAddr       ; Get start address
        LDY     StartAddr + 1
        JSR     PrintAddress    ; Display address
        JSR     PrintSpace      ; and then a space
        LDY     #0
@loop1: LDA     (StartAddr),Y   ; Get byte of data from memory
        JSR     PrintByte       ; Display it in hex
        JSR     PrintSpace      ; Followed by space
        INY     
        CPY     #BYTESPERLINE   ; Print 8/4 bytes per line
        BNE     @loop1
        JSR     PrintSpace
        LDY     #0
@loop2: LDA     (StartAddr),Y   ; Now get the same data
        JSR     PrintAscii      ; Display it in ASCII
        INY     
        CPY     #BYTESPERLINE   ; 8/4 characters per line
        BNE     @loop2
        JSR     PrintCR         ; new line
        POP_AXY                 ; Pop A, X, Y from stack
        RTS

; Gets a hex digit (0-9,A-F). Echoes character as typed.
; ESC key cancels command and goes back to command loop.
; If RETOK is zero, ignore Return key.
; If RETOK is non-zero, pressing Return will cause it to return with A=0 and carry set.
; If CHAROK is non-zero, pressing a single quote allows entering a character.
; Ignores invalid characters. Returns binary value in A
; Registers changed: A
GetHex: JSR     WaitChar
        CMP     #ESC            ; ESC key?
        BNE     @checkRet
        JSR     PrintCR
        PLA                     ; pop return address on stack
        PLA     
        LDA     #0
        STA     CHAROK          ; Clear flag to accept character input
        JMP     MainLoop        ; Abort command
@checkRet:
        CMP     #CR             ; Return key?
        BNE     @next
        LDA     RETOK           ; Flag set to check for return?
        BEQ     GetHex          ; If not, ignore Return key
        LDA     #0
        SEC                     ; Carry set indicates Return pressed
        RTS     
@next:  CMP     #'''            ; Single quote for character input?
        BNE     @next1
        LDA     CHAROK          ; Are we accepting character input?
        BEQ     GetHex          ; If not, ignore character
        LDA     #1              ; Set flag that we are in character input mode
        STA     CHARMODE
        JSR     WaitChar        ; Get a character
        CLC                     ; Normal return
        RTS     
@next1: JSR     ToUpper
        CMP     #'0'
        BMI     GetHex          ; Invalid, ignore and try again
        CMP     #'9' + 1
        BMI     @Digit
        CMP     #'A'
        BMI     GetHex          ; Invalid, ignore and try again
        CMP     #'F' + 1
        BMI     @Letter
        JMP     GetHex          ; Invalid, ignore and try again
@Digit: SEC     
        SBC     #'0'            ; convert to value
        CLC     
        RTS     
@Letter:SEC     
        SBC     #'A' - 10       ; convert to value
        CLC     
        RTS

; Get Byte as 2 chars 0-9,A-F
; Echoes characters as typed.
; Ignores invalid characters
; Returns byte in A
; If RETOK is zero, ignore Return key.
; If RETOK is non-zero, pressing Return as first character will cause it to return with A=0 and carry set.
; If CHAROK is non-zero, pressing a single quote allows entering a character.
; Registers changed: A
GetByte:JSR     GetHex
        BCC     @NotRet
        RTS                     ; <Return> was pressed, so return
@NotRet:PHA                     ; Save character
        LDA     CHARMODE        ; Are we in character input mode?
        BEQ     @Normal
        LDA     #0              ; If so, we got our byte as a character. Clear charmode.
        STA     CHARMODE
        CLC
        PLA                     ; Restore character
        RTS                     ; Normal return
@Normal:PLA
        ASL
        ASL
        ASL
        ASL
        STA     Temp1           ; Store first nybble
        LDA     CHAROK          ; Get value of CHAROK
        STA     T2              ; Save it
        LDA     #0
        STA     CHAROK          ; Disable char input for second nybble of a byte
@IgnoreRet:     
        JSR     GetHex
        BCS     @IgnoreRet      ; If <Return> pressed, ignore it and try again
        CLC     
        ADC     Temp1           ; Add second nybble
        STA     Temp1           ; Save it
        LDA     T2              ; Restore value of CHAROK
        STA     CHAROK
        LDA     Temp1           ; Get value to return
        RTS

; Get Address as 4 chars 0-9,A-F
; Echoes characters as typed.
; Ignores invalid characters
; Returns address in X (low), Y (high)
; Registers changed: X, Y
GetAddress:
        PHA                     ; Save A
        JSR     GetByte         ; Get the first (most significant) hex byte
        BCS     @RetPressed     ; Quit if Return pressed
        TAY                     ; Save in Y
        LDA     #0
        STA     RETOK           ; One byte already entered so can't hit return now for default.
        JSR     GetByte         ; Get the second (least significant) hex byte
        TAX                     ; Save in X
@RetPressed:
        PLA                     ; Restore A
        RTS

; Print 16-bit address in hex
; Pass byte in X (low) and Y (high)
; Registers changed: None
PrintAddress:
        PHA                     ; Save A
        TYA                     ; Get low byte
        JSR     PrintByte       ; Print it
        TXA                     ; Get high byte
        JSR     PrintByte       ; Print it
        PLA                     ; Restore A
        RTS

; Print byte as ASCII character or "."
; Pass character in A.
; Registers changed: None
PrintAscii:
        CMP     #SP             ; first printable character (space)
        BMI     NotAscii
        CMP     #'~' + 1        ; last printable character (~)
        BPL     NotAscii
        JMP     PrintChar

NotAscii:
        PHA                     ; save A
        LDA     #'.'            ; print a dot
        BNE     PrintCharacter

; Print a carriage return
; Registers changed: None
PrintCR:PHA
        LDA     #CR
        BNE     PrintCharacter

; Print a space
; Registers changed: None
PrintSpace:
        PHA
        LDA     #SP
PrintCharacter:
        JSR     PrintChar
        PLA
        RTS

; Print a string
; Pass address of string in X (low) and Y (high).
; String must be terminated in a null (zero).
; Registers changed: None
PrintString:
        PHA                     ; Save A
        TYA     
        PHA                     ; Save Y
        STXY    Temp1           ; Save in page zero so we can use indirect addressing      
        LDY     #0              ; Set offset to zero
@loop:  LDA     (Temp1),Y       ; Read a character
        BEQ     @end            ; Done if we get a null (zero)
        JSR     PrintChar       ; Print it
        INC16   Temp1           ; Increment address     
        JMP     @loop           ; Go back and print next character
@end:   PLA     
        TAY                     ; Restore Y
        PLA                     ; Restore A
        RTS

; Embedded string printer. Unpops the stack to find the embedded
; string. It outputs one character at a time until a $00 marker is
; found. Then it jumps back to the calling program just beyond the
; string. Based on code from "Assembly Cookbook for the Apple II/IIe
; by Don Lancaster.
Imprint:STXY    XSAV2           ; Save registers into XSAV2, YSAV2
        STA     ASAV2       
        PLA                     ; Get pointer low and save
        STA     Temp2  
        PLA                     ; Get pointer high and save
        STA     Temp2 + 1        
        LDY     #$00            ; No indexing
NXTCHR2:INC16   Temp2           ; Get next high address
        LDA     (Temp2),Y       ; Get character
        BEQ     @end            ; If zero marker
        JSR     PrintChar       ; Print character
        JMP     NXTCHR2         ; Branch back
@end:   LDA     Temp2 + 1       ; Restore PC low
        PHA         
        LDA     Temp2           ; Restore PC high
        PHA         
        LDX     XSAV2       
        LDY     YSAV2           ; Restore registers
        LDA     ASAV2       
        RTS                     ; And exit

; Print byte as two hex chars.
; Taken from Woz Monitor PRBYTE routine ($FFDC).
; Pass byte in A
; Registers changed: A
PrintByte:
        PHA                     ; Save A for LSD.
        LSR     
        LSR     
        LSR                     ; MSD to LSD position.
        LSR     
        JSR     PrintHex        ; Output hex digit.
        PLA                     ; Restore A.
                                ; Falls through into PrintHex routine

; Print nybble as one hex digit.
; Take from Woz Monitor PRHEX routine ($FFE5).
; Pass byte in A
; Registers changed: A
PrintHex:
        AND     #$0F            ; Mask LSD for hex print.
        ORA     #'0'            ; Add "0".
        CMP     #$3A            ; Digit?
        BCC     PrintChar       ; Yes, output it.
        ADC     #$06            ; Add offset for letter.
                                ; Falls through into PrintChar routine

; Output a character
; Pass byte in A
; Registers changed: none
PrintChar:
        PHP                     ; Save status
        PHA                     ; Save A as it may be changed
        JSR     PutChar         ; Output character in A
        PLA                     ; Restore A
        PLP                     ; Restore status
        RTS                     ; Return.

; Output a character multiple times
; A contains character to print.
; X contains number of times to print.
; Registers changed: X
PrintChars:
        JSR     PrintChar
        DEX
        BNE     PrintChars
        RTS

; Ask user whether to continue or not. Returns with carry clear if
; user selected <space> to continue, carry set if user selected <ESC>
; to stop.
; Registers changed: none
PromptToContinue:
        PUSH_AXY                ; Push A, X, Y onto stack
        JSR     Imprint
        .asciiz "  <Space> to continue, <ESC> to stop"
@SpaceOrEscape:
        JSR     WaitChar
        CMP     #' '
        BEQ     @cont
        CMP     #ESC
        BNE     @SpaceOrEscape
        SEC                     ; carry set indicates ESC pressed
        BCS     @end
@cont:  CLC     
@end:   JSR     PrintCR
        POP_AXY                 ; Pop A, X, Y from stack
        RTS

; Check if start address in SH/SL is less than or equal to end address
; in EH/EL. If so, return with carry clear. If not, print error
; message and return with carry set.
RequireStartNotAfterEnd:
; Check that start address <= end address
        LDA     StartAddr + 1
        CMP     EndAddr + 1
        BCC     @end
        BNE     @invalid
        LDA     StartAddr
        CMP     EndAddr
        BCC     @end
        BEQ     @end
@invalid:
        JSR     Imprint
        .byte   "Error: start must be <= end", CR, 0
        SEC
@end:   RTS

; Option picker. Adapted from "Assembly Cookbook for the Apple II/IIe" by Don Lancaster.
; Call with command letter in A.
; Registers affected: X
OPICK:  TAY                     ; save A
; Convert to upper case so that lowercase commands are accepted
        JSR     ToUpper
        LDX     #MATCHN         ; Get legal number of matches
SCAN:   CMP     MATCHFL, X      ; Search for a match
        BEQ     GOTMCH          ; Found
        DEX                     ; Try next
        BPL     SCAN
GOTMCH: INX                     ; Makes zero a miss
        JSR     GetParameters
        TXA                     ; Get jump vector
        ASL     A               ; Double pointer
        TAX     
        LDA     JMPFL+1, X      ; Get page address first!
        PHA                     ; and force on stack
        LDA     JMPFL, X        ; Get position address
        PHA                     ; and force on stack
        TYA                     ; restore A
        RTS                     ; Jump via forced subroutine return

; MATCHN holds the number of matches less one.
; MATCHFL holds the legal characters.
; JMPFL holds the jump vectors (minus 1).

        MATCHN = JMPFL-MATCHFL-1

MATCHFL:.byte   "?CDFKLNPTRW"

no_param_mask = (0 << 0)
start_mask =    (1 << 7)
end_mask =      (1 << 6)
dest_mask =     (1 << 5)
data_mask =     (1 << 4)
byte_mask =     (1 << 3)
char_mask =     (1 << 2)

PARAMS: .byte   no_param_mask                           ; Invalid                     
        .byte   no_param_mask                           ; Help
        .byte   start_mask | end_mask | dest_mask       ; Copy
        .byte   start_mask                              ; Dump
        .byte   start_mask | end_mask | data_mask       ; Fill
        .byte   start_mask | end_mask                   ; Checksum
        .byte   no_param_mask                           ; ClearScreen
        .byte   byte_mask                               ; Numbered test
        .byte   start_mask | char_mask                  ; ScopeLoop
        .byte   start_mask | end_mask                   ; Test
        .byte   start_mask | byte_mask                  ; Read
        .byte   start_mask                              ; Write

JMPFL:  .word   Invalid-1
        .word   Help-1
        .word   Copy-1
        .word   Dump-1
        .word   Fill-1
        .word   Checksum-1
        .word   ClearScreen-1
        .word   NumberedTest-1
        .word   ScopeLoop-1
        .word   Test-1
        .word   Read-1
        .word   Write-1

NumberedTest:
        ;
        ; Test required in Temp1
        ;
        LDA     Temp1                   ; Get user entry
        CMP     #$05                    ; Max test number
        BCC     NumberedTestRangeGood   ; Branch if 0 <= Temp < $05
        RTS                             ; Invalid test number
NumberedTestRangeGood:
        ASL                             ; Multiply index by 2
        TAX
        LDA     NumberedTestLookup+1, X ; Get high byte of address
        PHA                             ; Push high byte to stack
        LDA     NumberedTestLookup, X   ; Get low byte of address
        PHA                             ; Push low byte to stack
        RTS                             ; "Return" to the address on the stack

NumberedTestLookup:
        .word   DisplayTest-1           ; Note the -1 required for RTS trick
        .word   DisplayTestHorizonal-1
        .word   DisplayTestVertical-1
        .word   DisplayTestLeds-1
        .word   DisplayTestSevSeg-1



        ;
        ; .word   SwitchesTest
        ; ;
        ; .word   ADCTest
        ; ;
        ; .word   DACRampTest
        ; .word   DACRampTest0
        ; .word   DACRampTest1
        ; .word   DACRampTest2
        ; .word   DACRampTest3
        ; .word   DACRampTest4
        ; .word   DACRampTest5
        ; .word   DACRampTest6
        ; .word   DACRampTest7
        ; ;
        ; .word   TapeSyncTest
        ; .word   GateTest
        ; ;
        ; .word   MidiTest
        ; ;
        ; .word   CartridgeTest



GetParameters:
        PUSH_AXY                ; Save A, X, Y on stack
        LDA     PARAMS, X       ; Get parameter mask
        STA     Parameters      ; Store the selected parameter mask in Temp1

        ASL     Parameters
        BCC     NoStart
        ;start_mask   
        JSR     PrintSpace      ; print space
        JSR     GetAddress      ; prompt for start address
        STXY    StartAddr       ; store address

NoStart:ASL     Parameters
        BCC     NoEnd
        ;end_mask    
        JSR     PrintSpace      ; print space
        JSR     GetAddress      ; prompt for end address
        STXY    EndAddr         ; store address  

NoEnd:  ASL     Parameters
        BCC     NoDest
        ;dest_mask     
        JSR     PrintSpace      ; print space
        JSR     GetAddress      ; prompt for destination address
        STXY    DestAddr        ; store address

NoDest: ASL     Parameters
        BCC     NoHex
        ;data_mask
        JSR     PrintSpace      ; print space
        JSR     GetHexBytes     ; Get data bytes (char mode enabled)

NoHex:  ASL     Parameters
        BCC     NoLength
        ;byte_mask 
        JSR     PrintSpace
        JSR     GetByte         ; Get data byte (ESC will exit)
        STA     DestAddr        ; Store data byte

NoLength:
        ASL     Parameters
        BCC     NoParams
        ;char_mask
        JSR     PrintSpace      ; print space
        JSR     WaitChar        ; Get a character
        STA     Temp2           ; Store 'R' or 'W'

NoParams:
        POP_AXY                 ; Restore Y, X, A from stack
        RTS                     ; Return

; Variable length hex number input routine.
; Enter hex bytes from the keyboard terminated in <Return> or <ESC>.
; Characters are echoed.
; Can be up to [InBufferLen] bytes.
; Returns:
;   Length stored at IN.
;   Characters stored starting at IN+1
; Registers changed: A, X
GetHexBytes:
        LDA     #1
        STA     CHAROK          ; Set flag to accept character input
        STA     RETOK           ; Set flag to accept <Return> key
        LDX     #0              ; Initialize index into buffer
@loop:  JSR     GetByte         ; get hex number from keyboard (byte)
        BCS     @return         ; Branch if key was <Return>
        STA     IN+1, X         ; Store character in buffer (skip first length byte)
        INX                     ; Advance index into buffer
        CPX     #InBufferLen    ; Buffer full?
        BNE     @loop           ; If not, go back and get more input
        JSR     PrintCR
@return:
        STX     IN              ; Store length of string
        LDA     #0
        STA     RETOK           ; Clear flag to accept <Return> key
        STA     CHAROK          ; Clear flag to accept character input
        RTS                     ; Return

; Clear screen
; Registers changed: none
ClearScreen:
; Clear screen by printing 40 carriage returns.
        PUSH_AX                 ; save AX
        LDA     #CR
        LDX     #40
        JSR     PrintChars
        POP_AX                  ; restore XA
        RTS

; Convert A to uppercase if it is a lowercase letter.
ToUpper:CMP     #'a'            ; Is it 'a' or higher?
        BMI     @end
        CMP     #'z'+ 1         ; Is it 'z' or lower?
        BPL     @end
        AND     #%11011111      ; Convert to upper case by clearing bit 5
@end:
        RTS

; Strings

WelcomeMessage:
        .byte   CR,"SDS6MON",CR
        .byte      "=======",CR, 0

; Help string.
HelpString:
        .Byte   "Copy          C <start> <end> <dest>", CR
        .Byte   "Dump          D <start>", CR
        .Byte   "Fill          F <start> <end> <data>...", CR
        .Byte   "Checksum      K <start> <end>", CR
        .Byte   "Clr screen    L", CR
        .Byte   "Numbered Test N <test>", CR
        .Byte   "Loop          P <address> <R/W> [<data>]", CR
        .Byte   "Test          T <start> <end>", CR
        .Byte   "Read          R <address> <length>", CR
        .Byte   "Write         W <address> <data>...", CR
        .Byte   "Help          ?", CR, 0

; Write character.
; OSWRCH: Write character
; On entry:  A=character to write
; On exit:   all preserved

PutChar:PHA
        CMP     #12             ; VDU code 12?
        BEQ     Clear
SerialOutWait:
.ifndef DEBUG
        LDA     ACIAStatus
        AND     #TDRE
        CMP     #TDRE
        BNE     SerialOutWait
.endif
        PLA
.ifndef DEBUG
        STA     ACIAData
.else
        STA     putc            ; Write character to emulated terminal 
.endif
        RTS

; VDU 12: Clear screen and move move cursor to home (top left corner).
; Implement by sending ANSI escape sequence "<ESC>[2J<ESC>[H".

Clear:  TYA                     ; Save Y
        PHA
        LDY     #0
@loop:  LDA     ClearMsg, Y
        BEQ     @end
        JSR     PutChar
        INY
        BNE     @loop
@end:   PLA                     ; Restore Y
        TAY
        PLA                     ; Restore A
        RTS

ClearMsg:
        .byte   ESC,"[2J",ESC,"[H",0

; Read character (non blocking).
; Character returned in A.
GetChar:
.ifndef DEBUG
        LDA     ACIAStatus
        AND     #RDRF
        CMP     #RDRF
        BNE     @noChar         ; Branch if no character waiting
        LDA     ACIAData
        BNE     @end
@noChar:LDA     #0              ; No character waiting
.else
        LDA     getc            ; Get character from emulated terminal
.endif
@end:   RTS

; Read character (blocking).
; Character returned in A.
; If an error occurred (usually, Escape being pressed), then the carry
; flag is set on exit. If the error was Escape, then A will be $1B.
WaitChar:
        JSR     GetChar
        BEQ     WaitChar        ; Branch if no character waiting
        CLC                     ; Carry clear if no error
        CMP     #ESC            ; Escape?
        BNE     @end
        SEC                     ; Carry set if error (e.g. Escape pressed)
 @end:  RTS

.segment "VECTORS"

.word   NMIHandler              ; NMI
.word   Restart                 ; RESET
.word   IRQHandler              ; IRQ/BRK

.end
