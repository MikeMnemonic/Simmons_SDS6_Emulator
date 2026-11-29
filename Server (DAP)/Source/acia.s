.include "inc/acia.inc"

.global DEBUG

.segment "CODE"

setup_acia:
        LDA     #ACIA_RESET     ; Reset 6850
        STA     ACIAControl
        lda     ACIAStatus
        lda     ACIAData
        LDA     #(DATA8N1|DIV16); Set ACIA to 8N1 and divide by 16 clock (31250 baud)
        STA     ACIAControl
        RTS

acia_write:
        php     
        sta     ACIAData            ; write byte to transmit data register
        plp     
        rts     

acia_read:
        php     
        clc     
        lda     ACIAStatus          ; check if receiver data register is full
        and     #RDRF_MASK
        beq     @done
        lda     ACIAData            ; read byte from receive data register
        plp
        sec
        rts
@done:
        plp
        clc
        rts
