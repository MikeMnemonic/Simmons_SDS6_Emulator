.include "./inc/via.inc"

.segment "CODE"

;
; Setup the PIO on the 6522 VIA
;
setup_via:
        LDA     #$FE
        STA     VIA_DDRB        ; Port B [7] input, [6..0] outputs (debug)
        LDA     #$00
        STA     VIA_DDRA        ; Port A outputs (D/A converter)   
        STA     VIA_PORTA       ; D/A converter = 0V
        STA     VIA_PORTB       ; Clear RAM error indicator -> $00
        TAX
        RTS
