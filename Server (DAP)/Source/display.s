.include "inc/macro.inc"
.include "inc/display.inc"
.include "inc/memtest4.inc"

; Display Addresses
DspMatrixLedAddr     = __DISPLAY_BASE__ + $00    ; Bit map for the switch LEDs
SevenSegLeftAddr     = __DISPLAY_BASE__ + $05
SevenSegRightAddr    = __DISPLAY_BASE__ + $06
DspMatrixLeftAddr    = __DISPLAY_BASE__ + $10    ; Bit map for the display (Left hand)
DspMatrixRightAddr   = __DISPLAY_BASE__ + $20    ; Bit map for the display (Left hand)

MatrixIndexMAX       = $10
LedIndexMAX          = $08
CursorIndexMAX       = $28

.segment "ZEROPAGE"

DisplayBuffer:
DisplayBufferLeft:   .res $10
DisplayBufferRight:  .res $10

DisplayBufferLEDs:   .res $10

MatrixIndex:         .res 1
LedIndex:            .res 1
CursorIndex:         .res 1     ; Scan column

.segment "DATA"
state:               .res 1     ; The test state (0-4)
ledHorTestPattern:   .res 1
ledColCounter:       .res 1
ledRowCounter:       .res 1
sevenSegTestPattern: .res 1

.segment "CODE"

; IQR
IRQHandler:
        PUSH_AXY                ; Push A, X, Y onto stack
        ;
        ; Handle the index counter
        ; Used to copy from $40 (Left) & $50 (Right)
        ;
        LDA     #$00
        LDX     MatrixIndex
        INX
        CPX     #MatrixIndexMAX
        BNE     MatrixIndexNoOF
        TAX
MatrixIndexNoOF:
        STX     MatrixIndex
        ; Handle the LED index
        ; All switch LEDs and 7 segment
        LDX     LedIndex
        NOP     
        NOP     
        NOP     
        INX     
        CPX     #LedIndexMAX
        BNE     LedIndexNoOF
        LDX     #$00
LedIndexNoOF:  
        STX     LedIndex
        LDX     CursorIndex
        INX     
        CPX     #CursorIndexMAX
        BNE     CursorIndexNoOF
        LDX     #$00
CursorIndexNoOF: 
        STX     CursorIndex
        LDX     MatrixIndex
        LDA     DisplayBufferLeft, X
        STA     DspMatrixLeftAddr, X
        LDA     DisplayBufferRight, X
        STA     DspMatrixRightAddr, X
        LDX     LedIndex
        LDA     DisplayBufferLEDs, X
        STA     DspMatrixLedAddr, X
        ;
        ; Highlight the cursor line
        ;
        LDX     CursorIndex
        BNE     IRQCleanup
        LDA     #$ff
        STA     DspMatrixLeftAddr, X
IRQCleanup:  
        POP_AXY                 ; Pop A, X, Y from stack
        CLI
        RTI

Bit_to_mask:
        ; Input:  X = bit number (0-7)
        ; Output: A = mask with only that bit set
        LDA     #$01
@loop:  BEQ     @end
        ASL     A
        DEX
        BNE     @loop
@end:   RTS

PixelSet:
        ; Set a pixel in the display buffer
        ; Y = column (0-31) (unmodified)
        ; X = row (0-7)     (unmodified)
        ;
        TXA
        PHA
        JSR     Bit_to_mask
        ORA     DisplayBuffer, Y
        JMP     PixelStore

PixelClear:
        ; Clear a pixel in the display buffer
        ; Y = column (0-31) (unmodified)
        ; X = row (0-7)     (unmodified)
        ;
        TXA
        PHA
        JSR     Bit_to_mask
        EOR     #$FF
        AND     DisplayBuffer, Y
        JMP     PixelStore

PixelToggle:
        ; Toggle a pixel in the display buffer
        ; Y = column (0-31) (unmodified)
        ; X = row (0-7)     (unmodified)
        ;
        TXA
        PHA
        JSR     Bit_to_mask
        EOR     DisplayBuffer, Y
PixelStore:
        STA     DisplayBuffer, Y
        PLA
        TAX
        RTS

DisplayTest:
        ; Light up all pixels in the display buffer
        JSR     DisplayTestHReset
        JSR     DisplayTestVReset
        JSR     DisplayTestLedsReset
        JSR     DisplayTestSevSegReset
        ;
        LDA     #$00
        STA     state
        ; 0 - Horizontal
        ; 1 - Vertical
        ; 2 - LEDs
        ; 3 - Seven Segment left
        ; 4 - Seven Segment left
        LDA     #$01
        STA     ledHorTestPattern
        STA     sevenSegTestPattern
DisplayTestLoop:
        JSR     DisplayTestHorizonal
        JSR     DisplayTestVertical
        JSR     DisplayTestLeds
        JSR     DisplayTestSevSeg
        CLC
        BCC     DisplayTestLoop                 ; Branch always

        ;
        ; Horizontal lines
        ; Scan top to bottom a horizontal line
        ;
DisplayTestHorizonal:
        LDX     #MatrixIndexMAX - 1
        LDA     ledHorTestPattern
DTHColLoop:        
        STA     DisplayBufferLeft, X            ; Store the test value
        STA     DisplayBufferRight, X
        DEX                                     ; Next column
        BPL     DTHColLoop
        ;
        ROL     ledHorTestPattern               ; Next ROW
        BCC     DisplayTestReturn               ; Branch if more ROWs to go
        ;
DisplayTestHReset:
        LDA     #$01                            
        STA     ledHorTestPattern               ; Reinitiallise the test pattern
DisplayTestReturn:
        RTS

        ;
        ; Vertical lines
        ; Scan left to right a vertical line on EACH half of the display
        ;
DisplayTestVertical:
        LDX     ledColCounter
        LDA     #$FF                            ; All LEDs on to form a column
        STA     DisplayBufferLeft, X            ; Store the test value
        STA     DisplayBufferRight, X
        DEC     ledColCounter                   ; Next column        
        BPL     DisplayTestReturn               ; Branch if more COLUMNS to go
        ;
        ; Decremented past 0
        ;
DisplayTestVReset:
        LDA     MatrixIndexMAX - 1
        STA     ledColCounter
        RTS

DisplayTestLeds:
DisplayTestLedsReset:
        RTS

DisplayTestSevSeg:
        LDA     sevenSegTestPattern
        STA     SevenSegLeftAddr                ; Store the test value
        STA     SevenSegRightAddr
        ROL     sevenSegTestPattern             ; Next ROW
        BCC     DisplayTestLoop                 ; Branch if more ROWs to go
        ;
DisplayTestSevSegReset:
        LDA     #$01                            
        STA     sevenSegTestPattern            ; Reinitiallise the test pattern
        RTS

DisplayClear:
        ; Clear the display buffer
        LDX     #$00    
DisplayClearLoop:
        LDA     #$00    
        STA     DisplayBufferLeft, X
        STA     DisplayBufferRight, X  
        INX
        CPX     #MatrixIndexMAX
        BNE     DisplayClearLoop
        RTS

DisplaySevenSegs:
        ; Display Reg.A to 2 * Sevent Segment Display
        ; Y (unmodified)
        ; X (unmodified)
        ;
        ; Write RAM test page MSB (Reg.A) to 7 segment display
        ;
        PUSH_AX                 ; Save A, X
        AND     #$0f
        TAX
        LDA     HEX_TABLE, X    ; Load segment pattern from table
        STA     SevenSegRightAddr
        PLA                     ; Restore Reg.A
        LSR     A
        LSR     A
        LSR     A
        LSR     A
        TAX
        LDA     HEX_TABLE, X    ; Load segment pattern from table        
        STA     SevenSegLeftAddr
        PLA
        TAX                     ; Restore Reg.X
        RTS

; Segment Table (Common Cathode)
; Indices 0-F
HEX_TABLE:
        .byte   $3F, $06, $5B, $4F, $66, $6D, $7D, $07  ; 0-7
        .byte   $7F, $6F, $77, $7C, $39, $5E, $79, $71  ; 8-F
