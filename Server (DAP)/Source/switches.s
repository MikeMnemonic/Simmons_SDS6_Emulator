.include "inc/macro.inc"
.include "inc/fifo.inc"
.include "inc/switches.inc"
.include "inc/display.inc"

.segment "ZEROPAGE"

; Scan each button under display the 8 further parallel bytes
SwitchScanMax = 40

switchDebounceArray:    .res    70      ; 70 switches on the panel

.segment "DATA"

switchScanIndex:        .res    1

.segment "CODE"

SwitchInit:     
    LDA     #$00
    STA     switchScanIndex
    JSR     FIFO_Init                   ; Initialize the FIFO (for switch press event)
    RTS

SwitchScan:
; If scan index < 32, we are reading the single bit (D7) switches under the LED matrix
    LDX     switchScanIndex
    CPX     #32
    BCC     SINGLE_BIT_SWITCHES
    TXA
    SBC     #32
    TAX
    JMP     MULTI_BIT_SWITCHES

SINGLE_BIT_SWITCHES:
    ; Single bit switches - read D7 of each byte from display buffer
    LDA     switchDebounceArray, X      ; Get current debounce byte value
    PHA
    ;
    LDA     DspMatrixLeftAddr, X        ; Get switch value
    ROL                                 ; Move D7 to Carry
    ROL     switchDebounceArray, X      ; Move Carry into debounce byte
    PLA
    CMP     switchDebounceArray, X      ; Value changed?
    BNE     CheckForSwitchEvent         ; Yes, check for a switch event ($00 or $FF)
    ;
    BEQ     NextIndex                   ; No switch event, goto next index

MULTI_BIT_SWITCHES:
    ; Multi bit switches - read 8 bits from display buffer
    LDA     __DISPLAY_BASE__, X



CheckForSwitchEvent:
    LDA     switchDebounceArray, X      ; Get new value
    CMP     #$00                        ; Test for key down
    BNE     NoKeyDown
    ;
    ; Key DOWN event
    ;
    BEQ     KeyEnqueue                  ; Add this switch to the event queue

NoKeyDown: 
    CMP     #$FF                        ; Test for key up
    BNE     NextIndex
    ;
    ; Key Up
    ;
    ORA     #$80                        ; Set top bit to indicate 'UP'
KeyEnqueue:
    JSR     FIFO_Enqueue                ; Add this switch to the event queue

NextIndex:   
    INX 
    CPX     #SwitchScanMax
    BNE     NoIndexOverflow
    LDA     #$00
    TAX
NoIndexOverflow:    
    STX     switchScanIndex             ; Store new result
    RTS