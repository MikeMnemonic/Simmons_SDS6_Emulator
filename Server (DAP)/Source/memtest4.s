; Memory test.
; Downloaded from http://www.willegal.net/appleii/6502mem.htm and adapted to the CC65 assembler.

.include "inc/macro.inc"
.include "inc/memtest4.inc"

; MACROS
;
; INCREMENT ADDRESS & COMPARE TO END ADDRESS
.macro INC_ADDRSC
        INC16   DestAddr
        CMP16   EndAddr, DestAddr
.endmacro

; SET TEST PATTERN
; only for tests 4 and 5 (address in address tests), make address High or Low
; equal to pattern
; test 4 is LSB of address
; test 5 is MSB of address
;
.macro SET_PATRN
        CPY        #4
        BNE        @TEST5
        LDA        DestAddr
        STA        TEST_PATRN
@TEST5: CPY        #5
        BNE        @EXIT
        LDA        DestAddr+$01
        STA        TEST_PATRN
@EXIT:
.endmacro

.segment "ZEROPAGE"
TEST_PATRN:   .res 1            ; Memory test - 1 byte - current test pattern
PASSES:       .res 1            ; Memory test - number of passes
LZ:           .res 1            ; Boolean for leading zero suppression

.segment "CODE"

; OUTPUT THE ERROR INFO and STOP
; TEST#, ADDRESS, PATTERN, ERROR
LoopError:
        SEC                     ; Set carry to indicate error
        RTS

; TESTS TYPE
;       0 = all zeros
;       1 = all ones
;       2 = floating 1s
;       3 = floating 0s
;       4 = address in address (LS 8 address bits)
;       5 = address in address (MS 8 address bits)
MemoryTest:
        INC16   EndAddr             ; add 1 to EndAddr since test goes to EndAddr-1
        LDA     #$00
        STA     PASSES              ; start at pass 0
REPEAT: LDA     #$00
        TAY                         ; TEST # in REG Y
        TAX                         ; X must be zero
        STA     TEST_PATRN          ; first pass all zeros
NX_PASS:CPY16   StartAddr, DestAddr ; INITIALISE DestAddr
LOOP1:  SET_PATRN                   ; sets up TEST_PATRN for address in address test
        LDA     TEST_PATRN
        STA     (DestAddr, X)       ; STORE PATTERN
        LDA     (DestAddr, X)       ; READ (save result of read in case of error)
        CMP     TEST_PATRN          ; CHECK
        BNE     LoopError           ; branch if error
        INC_ADDRSC
        BNE     LOOP1
        ;
        CPY16   StartAddr, DestAddr ; INITIALISE DestAddr
LOOP2:  SET_PATRN                   ; sets up TEST_PATRN for address in address test
        LDA     (DestAddr, X)       ; READ (save result of read in case of error)
        CMP     TEST_PATRN          ; CHECK
        BNE     LoopError           ; branch if error
        INC_ADDRSC
        BNE     LOOP2
        ;
        ; Pass Complete - see what is next
        ;
        CPY     #0              ; test 0 - all zeros complete
        BNE     CHK_TEST1
        ;
        ; move to test 1
        ;
        LDA     #$FF
NX_TEST:STA     TEST_PATRN
        INY                     ; move to next test:
NX_PASS1:
        JMP     NX_PASS

CHK_TEST1:
        CPY     #1              ; all ones complete?
        BNE     CHK_TEST2

; test 1 - all zeros complete

        LDA     #$01
        BNE     NX_TEST         ; always

CHK_TEST2:
        CPY     #2              ; floating 1s in progress or done
        BNE     CHK_TEST3
;
; pass of test 2 complete - 8 passes in all with 1 in each bit position
;
        ASL     TEST_PATRN      ; shift left - zero to LSB- MSB to CARRY
        BCC     NX_PASS1
;
; all test 2 passes complete - prepase for test 3
;
        LDA     #$7F
        BNE     NX_TEST         ; always branch
   
CHK_TEST3:                      ; floating zeros in progress or done
        CPY     #3
        BNE     CHK_TEST4
;
; pass of test 3 complete - 8 passes in all with 0 in each bit position
;
        SEC
        ROR     TEST_PATRN      ; rotate right - Carry to MSB, LSB to Carry
        BCS     NX_PASS1        ; keep going until zero bit reaches carry
   
NXT_ADDR_TEST:   
        INY                     ; move to test 4 or 5 - address in address
        BNE     NX_PASS1        ; aways
;
; ADDRESS IN ADDRESS tests - two test only make one pass each
;
CHK_TEST4:
        CPY     #4              ; address in address (low done)?
        BEQ     NXT_ADDR_TEST   ; if test 4 done, start test 5

; test 5 complete - we have finished a complete pass
        CLC                     ; Clear carry to indicate valid
        RTS

MemoryTestLoop:
        INC16   EndAddr         ; add 1 to EndAddr since test goes to EndAddr-1
        LDA     #$00
        STA     PASSES          ; start at pass 0
@Repeat:JSR     REPEAT
        ;
        JSR     Imprint
        .asciiz "Pass "
        INC     PASSES
        LDA     PASSES
        JSR     PrintByte
        JSR     PrintCR
        JSR     GetChar         ; Get character
        BEQ     @Repeat         ; No character, do another pass
        RTS

DisplayError:
        PHA
        STY     LZ              ; test # is in Y
        JSR     Imprint   
        .asciiz "Error: "   
        LDA     LZ   
        JSR     PrintByte       ; test #
        JSR     Imprint
        .asciiz " Addr: "
        LDA     DestAddr + $01
        JSR     PrintByte       ; OUTPUT DestAddr HI
        LDA     DestAddr   
        JSR     PrintByte       ; OUTPUT DestAddr LO
        JSR     Imprint   
        .asciiz " Exp: "   
        LDA     TEST_PATRN   
        JSR     PrintByte       ; OUTPUT EXPECTED
        JSR     Imprint   
        .asciiz " Read: "   
        PLA   
        JSR     PrintByte          ; OUTPUT ACTUAL
        JSR     PrintCR
FINISHED:
        RTS
