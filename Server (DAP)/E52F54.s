; da65 V2.19 - Git cc3c40c
; Created:    2026-09-16 21:01:28
; Input file: E52F54.bin
; Page:       1


        .setcpu "6502"

        .org     $E000
        
L0008           := $0008
L001C           := $001C
L2185           := $2185
L3028           := $3028
LD000           := $D000
LE000:  lda     $10
        bpl     LE005
        rts

LE005:  cmp     #$18
        bmi     LE00A
        rts

LE00A:  lda     #$18
        sta     $10
        rts

        nop
LE010:  cpx     #$00
        beq     LE01A
        stx     $8089
        jmp     LFD8A

LE01A:  ldx     #$B8
        stx     $8089
        stx     $0B
        lda     #$7F
        cli
        jmp     LF9CC

LE027:  ldx     #$00
        txa
LE02A:  sta     $0100,x
        inx
        cpx     #$90
        bne     LE02A
        jmp     LE42D

LE035:  lda     #$55
        sta     $60
        lda     #$40
        sta     $61
        lda     #$10
        sta     $63
        rts

LE042:  sta     $61
        jsr     LE216
        lda     #$00
        sta     $0200
        jsr     LF9A3
        rts

LE050:  cpx     #$21
        beq     LE064
        cpx     #$23
        beq     LE05B
LE058:  jmp     LE0E9

LE05B:  cmp     #$BF
        bne     LE058
        jsr     LE229
        beq     LE058
LE064:  cmp     #$7F
        bne     LE058
        jsr     LE829
        jsr     LFA26
        lda     #$95
        sta     $61
        lda     #$00
        sta     $18
        sta     $19
        lda     $0202
        sta     $1A
        lda     $0203
        sta     $1B
LE082:  jsr     LFA00
        cpx     #$21
        bne     LE082
        cmp     #$7F
        bne     LE090
        jmp     LFB98

LE090:  cmp     #$DF
        bne     LE0AB
        lda     #$88
        jsr     LE042
        lda     $02C8,x
        sta     $15
        lda     $02C9,x
        sta     $16
        bne     LE0A8
        jmp     LEE25

LE0A8:  jmp     LEE18

LE0AB:  cmp     #$EF
        bne     LE0C6
        lda     #$82
        jsr     LE042
        lda     $038E,x
        sta     $15
        lda     $038F,x
        sta     $16
        bne     LE0C3
        jmp     LEE25

LE0C3:  jmp     LEBAB

LE0C6:  cmp     #$BF
        bne     LE058
        lda     #$A0
        jsr     LE042
        lda     $0202,x
        sta     $15
        lda     $0203,x
        sta     $16
        bne     LE0E1
        jsr     LF985
        jmp     LFC0A

LE0E1:  txa
        pha
        jmp     LE139

        nop
        nop
        nop
LE0E9:  lda     $014A
        bne     LE0F1
        jmp     LFB14

LE0F1:  lda     $10
        lsr     a
        jsr     LE542
        sec
        lda     #$80
        sbc     $014B
        sta     $014B
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        tax
        lda     LE12F,x
        tay
        lda     $014B
        and     #$0F
        tax
        lda     LF1E2,x
        sty     $014B
        sed
        clc
        jsr     LE54C
        cld
        jsr     LFEBC
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
        jmp     LFB14

LE12F:  brk
        brk
        asl     $32,x
        pha
        .byte   $64
        .byte   $80
        stx     $EA,y
        nop
LE139:  lda     #$02
        sta     L001C
        lda     #$02
        sta     $1D
        jsr     LF887
        jmp     LEE25

LE147:  lda     #$00
        jsr     LEF3C
        jsr     LF214
        jsr     LF9A3
        lda     $02C8,x
        sta     $15
        lda     $02C9,x
        sta     $16
        bne     LE165
        lda     #$82
        sta     $27
        jmp     LF672

LE165:  ldy     $39
        lda     ($15),y
        jsr     LF203
        cmp     #$00
        bne     LE165
        lda     #$33
        sta     $3D
        dec     $39
        ldy     $39
        dey
        lda     ($1A),y
        jsr     LFEBC
        lda     $1A
        sta     $18
        lda     $1B
        sta     $19
        jmp     LEE42

LE189:  lda     #$FF
        ldx     #$00
LE18D:  sta     $40,x
        inx
        cpx     $0203
        bne     LE18D
        jsr     LE488
        rts

LE199:  txa
        pha
        lsr     a
        tax
        dex
        lda     #$80
LE1A0:  cpx     #$20
        bpl     LE1AA
        ora     $40,x
        sta     $40,x
        bne     LE1B4
LE1AA:  lsr     a
        tay
        txa
        sec
        sbc     #$20
        tax
        tya
        bne     LE1A0
LE1B4:  pla
        tax
        rts

LE1B7:  jsr     LFA26
        ldx     #$00
LE1BC:  inx
        inx
        cpx     #$C8
        beq     LE1CD
        lda     $0203,x
        beq     LE1BC
        jsr     LE199
        clc
        bcc     LE1BC
LE1CD:  jsr     LF3CE
        rts

LE1D1:  jsr     LFA26
        ldx     #$00
LE1D6:  inx
        inx
        cpx     #$C8
        beq     LE1E7
        lda     $02C9,x
        beq     LE1D6
        jsr     LE199
        clc
        bcc     LE1D6
LE1E7:  jsr     LE45B
        rts

LE1EB:  jsr     LFA26
        ldx     #$00
LE1F0:  inx
        inx
        cpx     #$C8
        beq     LE201
        lda     $038F,x
        beq     LE1F0
        jsr     LE199
        clc
        bcc     LE1F0
LE201:  jsr     LE45B
        rts

LE205:  jsr     LF55D
        lda     #$FF
        ldx     $0C
        cpx     #$20
        beq     LE212
        sta     $40,x
LE212:  jsr     LFA00
        rts

LE216:  jsr     LFBCF
        jsr     LEAB6
        rts

LE21D:  jsr     LE829
        lda     #$80
        sta     $60
        lda     #$08
        sta     $61
        rts

LE229:  sta     $014A
        sta     $06
        rts

LE22F:  lda     $68
        bne     LE236
        jsr     LFA25
LE236:  lda     #$00
        sta     $68
        ldx     #$68
        rts

LE23D:  jsr     LF6CA
        jsr     LE83A
        ldx     $0C
        dex
        stx     $04
        rts

LE249:  jsr     LF4A2
        ldy     $39
        cpy     #$02
        rts

LE251:  lda     #$00
        sta     $63
LE255:  jsr     LFA00
        cpx     #$20
        bne     LE255
        cmp     #$BF
        bne     LE255
        jsr     LFDE5
        rts

LE264:  brk
        asl     a
        .byte   $14
        asl     $3228,x
        .byte   $3C
        lsr     $50
        .byte   $5A
        brk
        brk
LE270:  lda     $06
        bne     LE27D
        sta     $014C
        sta     $014D
        jmp     LE77B

LE27D:  lda     $014C
        bne     LE28F
        jsr     LE743
        sta     $014C
        cmp     #$FF
        nop
        nop
        jmp     LE791

LE28F:  lda     $014D
        bne     LE297
        jmp     LE796

LE297:  jmp     LE7AF

LE29A:  sta     $62
        lda     $63
        ldy     $68
        beq     LE2A6
        ora     #$08
        bne     LE2A8
LE2A6:  and     #$F7
LE2A8:  sta     $63
        rts

LE2AB:  beq     LE2AF
        ora     #$C0
LE2AF:  ora     #$40
        rts

LE2B2:  lsr     a
        jsr     LE542
        sec
        lda     #$80
        sbc     $014B
        sta     $014B
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        tax
        lda     LE12F,x
        tay
        lda     $014B
        and     #$0F
        tax
        lda     LF1E2,x
        sty     $014B
        sed
        clc
        jsr     LE54C
        cld
        jsr     LFEBC
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
        rts

LE2EC:  jsr     LFA00
        cpx     #$23
        beq     LE2F4
LE2F3:  rts

LE2F4:  cmp     #$BF
        bne     LE2F3
        jsr     LEC18
        jsr     LFDE5
        lda     $10
        jsr     LE2B2
        ldx     #$30
        rts

LE306:  jsr     LFA00
        cmp     #$BF
        beq     LE30E
LE30D:  rts

LE30E:  cpx     #$23
        bne     LE30D
        lda     $10
        ldx     $0D
        beq     LE31C
        ldx     $20
        beq     LE30D
LE31C:  jsr     LE2B2
        ldx     #$30
        rts

LE322:  sta     $66
        jsr     LFA00
        cpx     #$21
        bne     LE32C
        rts

LE32C:  pla
        pla
LE32E:  pla
        pla
        ldx     #$20
        lda     #$00
        jmp     LFB03

LE337:  jsr     LFBCF
        lda     #$7E
        jsr     LE322
        cmp     #$BF
        bne     LE32E
        lda     #$30
        jsr     LE322
        cmp     #$DF
        bne     LE32E
        lda     #$6D
        jsr     LE322
        cmp     #$EF
        bne     LE32E
        rts

LE356:  lda     #$00
        sta     $1E
        lda     #$22
        sta     $1F
        lda     #$00
        sta     $1A
        lda     #$02
        sta     $1B
        rts

LE367:  lda     #$00
        sta     $1E
        lda     #$02
        sta     $1F
        lda     #$00
        sta     $1A
        lda     #$22
        sta     $1B
        rts

LE378:  ldy     #$00
        lda     #$A5
        cmp     ($1A),y
        beq     LE38E
        lda     #$4F
        sta     $65
        lda     #$4E
        sta     $66
LE388:  jsr     LFA00
        clc
        bcc     LE388
LE38E:  lda     #$00
        sta     ($1E),y
LE392:  iny
        lda     ($1A),y
        sta     ($1E),y
        cmp     ($1E),y
        bne     LE3EB
        cpy     #$FF
        bne     LE392
        inc     $1F
        inc     $1B
        lda     $1F
        cmp     $1D
        bne     LE392
        ldx     $1D
        cpx     #$40
        bne     LE3B5
        jsr     LE356
        clc
        bcc     LE3B8
LE3B5:  jsr     LE367
LE3B8:  ldy     #$00
LE3BA:  iny
        lda     ($1A),y
        cmp     ($1E),y
        bne     LE3EB
        cpy     #$FF
        bne     LE3BA
        inc     $1F
        inc     $1B
        lda     $1F
        cmp     $1D
        bne     LE3BA
        lda     #$A5
        ldx     $1D
        cpx     #$40
        bne     LE3DD
        sta     $2200
        clc
        bcc     LE3E0
LE3DD:  sta     $0200
LE3E0:  lda     #$77
        sta     $65
        lda     #$4E
        sta     $66
        clc
        bcc     LE3F9
LE3EB:  lda     #$4F
        sta     $65
        lda     #$47
        sta     $66
        lda     $1E
        sta     $40
        sty     $41
LE3F9:  jsr     LFA00
        clc
        bcc     LE3F9
LE3FF:  jsr     LFA26
        jsr     LFB84
        lda     #$08
        sta     $64
        jsr     LE337
        jsr     LE356
        lda     #$40
        sta     $1D
        jmp     LE378

LE416:  jsr     LFA26
        jsr     LFB84
        lda     #$20
        sta     $64
        jsr     LE337
        jsr     LE367
        lda     #$20
        sta     $1D
        jmp     LE378

LE42D:  lda     #$00
        sta     $0E
        sta     $0F
        sta     $23
        sta     $2A
        sta     $2B
        sta     $2C
        sta     $2D
        sta     $2E
        sta     $2F
        jmp     LE50B

LE444:  pha
        lda     $66
        and     #$7F
        sta     $66
        pla
        rts

LE44D:  jsr     LF022
        jsr     LE444
        rts

LE454:  jsr     LF04E
        jsr     LE444
        rts

LE45B:  jsr     LF3CE
        jsr     LE444
        rts

LE462:  lda     $27
        cmp     #$10
        bne     LE470
        lda     #$5B
        sta     $65
        lda     #$67
        sta     $66
LE470:  jsr     LE23D
        rts

LE474:  pha
        lda     $63
        and     #$F7
        sta     $63
        pla
        jsr     LFA25
        rts

LE480:  lda     #$A5
        sta     $0200
        lda     #$30
        rts

LE488:  jsr     LFA00
        cpx     #$20
        beq     LE490
LE48F:  rts

LE490:  cmp     #$7F
        bne     LE48F
        lda     #$7E
        sta     $65
        lda     #$33
        sta     $66
        clc
        bcc     LE488
LE49F:  ldy     #$00
        lda     ($1E),y
        clc
        adc     #$80
        jsr     LE2B2
        lda     #$28
        sta     $39
        rts

LE4AE:  lda     #$00
        sta     $06
        lda     #$4F
        sta     $65
        lda     #$5B
        sta     $66
LE4BA:  jsr     LFA00
        cpx     #$24
        bne     LE4BA
        cmp     #$7F
        bne     LE4BA
        sta     $06
        jmp     LE99A

LE4CA:  sta     $26
        jsr     LF06F
        sta     $3F
        rts

LE4D2:  lda     $3F
        bne     LE4D9
        jmp     LFC0A

LE4D9:  jsr     LFA26
        jsr     LFB84
        lda     $0D
        bne     LE4E7
        lda     #$20
        bne     LE4F0
LE4E7:  lda     $0E
        beq     LE4EE
        jmp     LFC0A

LE4EE:  lda     #$08
LE4F0:  sta     $61
        lda     $3F
        jsr     LFEBC
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
LE505:  jsr     LFA00
        clc
        bcc     LE505
LE50B:  lda     LD000
        jmp     LFA76

LE511:  lda     $0201
        beq     LE51D
        lda     $014F
        beq     LE51E
        lda     #$00
LE51D:  rts

LE51E:  lda     #$77
        rts

LE521:  ldx     #$FC
        jsr     LF7E6
        jsr     LFA25
        rts

        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
LE542:  cmp     #$6F
        bcc     LE548
        lda     #$6F
LE548:  sta     $014B
        rts

LE54C:  adc     $014B
        sec
        sbc     #$01
        rts

LE553:  lda     $014D
        bne     LE55B
        jsr     LE7EB
LE55B:  sta     $8099
        stx     $808F
        pla
        tay
        pla
        jmp     LFDE0

LE567:  lda     #$00
        sta     $3D
        sta     $3F
        jsr     LEBCF
        sta     $26
LE572:  lda     $62
        ldx     $26
        beq     LE57A
        ora     #$01
LE57A:  sta     $62
        jsr     LE692
        cpx     #$22
        bne     LE5A0
        cmp     #$EF
        bne     LE592
        lda     #$00
        sta     $26
        lda     $62
        and     #$FE
        clc
        bcc     LE57A
LE592:  cmp     #$7F
        bne     LE5A0
        lda     $3D
        beq     LE572
        jsr     LE61D
        jmp     LE749

LE5A0:  jsr     LE5A5
        bne     LE572
LE5A5:  cpx     #$25
        beq     LE5B0
        cpx     #$26
        beq     LE5B0
        ldx     #$27
        rts

LE5B0:  pha
        txa
        pha
        lda     $3D
        jsr     LFEBC
        pla
        tax
        pla
        jsr     LEA91
        lda     $11
        jsr     LF94B
        sta     $65
        jsr     LF06F
        nop
        nop
        jmp     LE645

LE5CD:  ldy     $29
        beq     LE5D4
        jmp     LF1D4

LE5D4:  ldy     $0D
        beq     LE5DB
LE5D8:  lda     #$32
        rts

LE5DB:  ldy     $3F
        beq     LE5D8
        cpx     #$22
        bne     LE5EE
        cmp     #$7F
        bne     LE5EE
        lda     $3D
        sta     $3F
        jmp     LE67C

LE5EE:  jsr     LE5A5
        lda     #$37
        rts

LE5F4:  lda     $26
        bne     LE5FB
        jmp     LF66C

LE5FB:  lda     #$00
        sta     $06
        sta     $27
        jmp     LE572

LE604:  lda     $28
        beq     LE613
        lda     #$20
        sta     $27
        ldx     #$00
        stx     $06
        jmp     LFDBA

LE613:  lda     $3F
        beq     LE61A
        jmp     LFEB4

LE61A:  jmp     LF13B

LE61D:  sta     $3F
        jsr     LE670
        rts

LE623:  lda     #$00
        sta     $3D
        sta     $3F
        jmp     LFC0A

LE62C:  lda     $3D
        bne     LE634
        jsr     LE829
        rts

LE634:  lda     $62
        ora     #$40
        sta     $62
        pla
        pla
        ldx     #$00
        stx     $28
        stx     $27
        jmp     LE572

LE645:  bne     LE64A
LE647:  ldx     #$27
        rts

LE64A:  sta     $3D
        cmp     $3F
        beq     LE647
        lda     $62
        ora     #$40
        sta     $62
        bne     LE647
LE658:  lda     $62
        and     #$CF
        sta     $62
        ldx     $26
        bne     LE666
LE662:  jsr     LFA00
        rts

LE666:  ldx     $3D
        beq     LE662
        ora     #$40
        sta     $62
        bne     LE662
LE670:  pha
        lda     $62
        ora     #$10
        sta     $62
        pla
        jsr     LFEBC
        rts

LE67C:  lda     $62
        and     #$30
        ora     #$10
        sta     $62
        lda     #$32
        rts

LE687:  lda     #$FF
        ldx     $0C
        cpx     #$20
        beq     LE691
        sta     $40,x
LE691:  rts

LE692:  jsr     LE687
        jsr     LE658
        rts

LE699:  jsr     LFF13
        beq     LE6A1
        jsr     LF672
LE6A1:  jsr     LE6E0
        lda     $66
        ora     #$80
        sta     $66
LE6AA:  lda     $62
        ora     #$40
        sta     $62
LE6B0:  ldx     $01
        bne     LE6AA
        ldx     $02
        cpx     #$25
        beq     LE6BE
        cpx     #$26
        bne     LE6C5
LE6BE:  lda     #$00
        sta     $62
        jmp     LF406

LE6C5:  jsr     LFA00
        cpx     #$22
        bne     LE6B0
        cmp     #$7F
        bne     LE6B0
        ldx     #$FF
        stx     $04
        inx
        stx     $27
        inx
        stx     $05
        stx     $06
        stx     $26
        bne     LE6B0
LE6E0:  jsr     LE687
        jsr     LF55D
        rts

LE6E7:  jsr     LFEBC
        lda     $2D
        bne     LE6EF
        rts

LE6EF:  jsr     LF06F
        jsr     LFF13
        beq     LE6FA
        jsr     LEBF2
LE6FA:  jsr     LE6E0
        rts

LE6FE:  and     #$EF
        ora     #$20
        sta     $62
        rts

LE705:  ldx     #$7F
LE707:  ldy     #$FF
LE709:  dey
        bne     LE709
        dex
        bne     LE707
        rts

LE710:  jsr     LFB84
        lda     #$4F
        sta     $65
        lda     #$6D
        sta     $66
        lda     #$04
LE71D:  pha
        lda     #$FF
        ldx     #$00
        jsr     LFA2F
        jsr     LE705
        jsr     LFA2E
        jsr     LE705
        pla
        tay
        dey
        tya
        bne     LE71D
        rts

        ldy     a:$40,x
        lda     $014D
        bne     LE740
        jmp     LFE2D

LE740:  jmp     LF17B

LE743:  lda     LD000
        inc     $05
        rts

LE749:  pha
        lda     #$FF
        sta     $04
        pla
        jmp     LF0A7

LE752:  lda     $26
        beq     LE759
        jmp     LF18A

LE759:  lda     $28
        bne     LE760
        jmp     LFDBD

LE760:  jmp     LF190

LE763:  lda     #$00
        sta     $808F
        jmp     LE000

LE76B:  stx     $808F
        ldx     #$04
LE770:  dex
        bne     LE770
        rts

LE774:  ldx     #$FC
        jsr     LF7E6
        bne     LE789
LE77B:  sta     $014E
        sta     $014F
        bit     $7000
        bmi     LE78C
        jsr     LF7DD
LE789:  jmp     LFE2D

LE78C:  jsr     LFBEB
        bne     LE789
LE791:  bne     LE79C
        jsr     LFBF8
LE796:  nop
        nop
        nop
        jmp     LFD8E

LE79C:  sta     $014D
        bit     $7000
        bmi     LE7AA
        jsr     LFBF8
LE7A7:  jmp     LE28F

LE7AA:  sta     $014E
        bmi     LE7A7
LE7AF:  lda     $014E
        bne     LE7BA
        jsr     LFBF2
        jmp     LFDAB

LE7BA:  jsr     LFBEB
        cpx     #$F8
        bne     LE7CC
        jsr     LE511
        bne     LE7C9
        jmp     LFD8E

LE7C9:  jmp     LFE2D

LE7CC:  cpx     #$FB
        bne     LE7D5
LE7D0:  jmp     LFA60

        nop
        nop
LE7D5:  cpx     #$FA
        beq     LE7D0
        cpx     #$FC
        bne     LE7E4
        lda     #$00
        sta     $014F
        beq     LE7C9
LE7E4:  cpx     #$FF
        bne     LE7C9
        jmp     LE623

LE7EB:  lda     $014C
        bpl     LE7F6
        and     #$7F
        sta     $014C
        rts

LE7F6:  jsr     LFBF2
        rts

        nop
        nop
        nop
        nop
        nop
        nop
LE800:  jsr     LF000
        lda     #$80
        sta     $60
        lda     #$00
        sta     $0D
        sta     $0E
LE80D:  jsr     LFA00
        cpx     #$21
        bne     LE80D
        cmp     #$BF
        bne     LE81B
        jmp     LE847

LE81B:  cmp     #$DF
        bne     LE822
        jmp     LECF9

LE822:  cmp     #$EF
        bne     LE80D
        jmp     LEAC6

LE829:  ldx     #$00
        ldy     #$00
LE82D:  lda     $60,x
        sta     $0140,x
        sty     $60,x
        inx
        cpx     #$07
        bne     LE82D
        rts

LE83A:  ldx     #$00
LE83C:  lda     $0140,x
        sta     $60,x
        inx
        cpx     #$07
        bne     LE83C
        rts

LE847:  lda     #$90
        sta     $60
        lda     $66
        ora     #$80
        sta     $66
        lda     #$60
        sta     $61
        lda     #$45
        sta     $62
        lda     #$14
        sta     $63
        lda     #$01
        sta     $64
        jsr     LFA00
        cmp     #$FE
        beq     LE88C
        cpx     #$25
        beq     LE870
        cpx     #$26
        bne     LE88C
LE870:  jsr     LE829
        jsr     LF4CE
        nop
        jsr     LE83A
        jsr     LF06F
        jsr     LFF13
        beq     LE887
        sta     $27
        jsr     LF672
LE887:  ldy     $0C
        dey
        sty     $04
LE88C:  ldy     #$00
        sty     $26
        iny
        sty     $21
        sty     $20
        sty     $06
        sty     $64
        tay
        lda     $66
        and     #$7F
        sta     $66
        tya
LE8A1:  cpx     #$00
        bne     LE8AE
        jsr     LFA38
LE8A8:  jsr     LFA00
        clc
        bcc     LE8A1
LE8AE:  cpx     #$23
        bne     LE8C6
        cmp     #$BF
        bne     LE8C6
        lda     $13
        beq     LE8C0
        lda     #$00
        sta     $13
        beq     LE8A8
LE8C0:  lda     #$71
        sta     $13
        bne     LE8A8
LE8C6:  cpx     #$21
        bne     LE8E2
        cmp     #$7F
        bne     LE8E2
        lda     #$20
        cmp     $0C
        bne     LE8D9
        jsr     LE22F
        stx     $06
LE8D9:  jsr     LEA40
        bne     LE8A8
        nop
        nop
        nop
        nop
LE8E2:  cpx     #$20
        bne     LE8F0
        cmp     #$BF
        bne     LE8F0
        nop
        nop
        nop
        jsr     LF4E1
LE8F0:  cpx     #$22
        bne     LE968
        cmp     #$EF
        bne     LE91A
        lda     #$00
        sta     $14
LE8FC:  ldy     #$00
        sty     $06
        jsr     LF1AD
LE903:  jsr     LFA00
        bne     LE903
        ldy     $02
        bne     LE90D
        iny
LE90D:  sty     $0C
        ldy     #$FF
        sty     $04
LE913:  jsr     LE83A
        stx     $06
        beq     LE8A8
LE91A:  cmp     #$DF
        bne     LE922
        sta     $14
        beq     LE8FC
LE922:  cmp     #$7F
LE924:  bne     LE8A8
        ldy     #$00
        sty     $06
        jsr     LF8ED
        tya
        sta     $68
        tax
        ldy     $0C
LE933:  lda     $40,x
        sta     $0100,x
        sta     $0100,y
        inx
        iny
        cpx     $0C
        bne     LE933
LE941:  jsr     LFA00
        bne     LE941
        ldx     #$00
        txa
LE949:  sta     $40,x
        inx
        cpx     #$20
        bne     LE949
        ldx     $02
        cpx     $0C
        bmi     LE958
        ldx     #$00
LE958:  ldy     #$00
LE95A:  lda     $0100,x
        sta     $40,y
        inx
        iny
        cpy     $0C
        bne     LE95A
LE966:  beq     LE913
LE968:  cpx     #$23
        bne     LE924
        cmp     #$DF
        bne     LE924
        jsr     LF8F5
        lda     $11
        sta     $0148
        lda     $12
        sta     $0149
        ldx     #$00
        stx     $11
LE981:  ldx     #$06
        stx     $12
        stx     $3A
        jsr     LEA39
        nop
        lda     #$41
        sta     $64
LE98F:  jsr     LFA00
        cpx     #$24
        bne     LE9AA
        cmp     #$7F
        bne     LE9AA
LE99A:  lda     $0148
        sta     $11
        lda     $0149
        sta     $12
        lda     #$00
        sta     $3A
        beq     LE966
LE9AA:  cmp     #$FE
        beq     LE981
        cpx     #$25
        beq     LE9B6
        cpx     #$26
        bne     LE9C5
LE9B6:  jsr     LF925
        cmp     #$00
        bne     LE9BF
        lda     #$01
LE9BF:  sta     $12
        sta     $3A
        bne     LE98F
LE9C5:  cpx     #$00
LE9C7:  bne     LE98F
        ldy     #$FF
        sta     $3C
LE9CD:  iny
        asl     a
        bcc     LE9CD
        sty     $3B
        ldx     $02
        lda     $40,x
        and     $3C
        beq     LE98F
        ldx     #$00
LE9DD:  ldy     $68,x
        bne     LE9F0
        ldy     $3A
        cpy     #$06
        beq     LE98F
LE9E7:  jsr     LEA28
        lda     #$00
        sta     $6A,x
LE9EE:  beq     LE98F
LE9F0:  tya
        and     #$C0
        cmp     #$80
        bne     LE9E7
        tya
        and     #$3F
        cmp     $02
        beq     LEA09
LE9FE:  inx
        inx
        cpx     #$80
        bmi     LE9DD
        nop
        nop
        jmp     LE4AE

LEA09:  ldy     $69,x
        tya
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        cmp     $3B
        bne     LE9FE
        ldy     $3A
        cpy     #$06
        bne     LEA23
LEA1A:  ldy     $6A,x
        sty     $68,x
        beq     LE9EE
        inx
        bne     LEA1A
LEA23:  jsr     LEA28
        bne     LE9C7
LEA28:  lda     $02
        ora     #$80
        sta     $68,x
        lda     $3B
        asl     a
        asl     a
        asl     a
        asl     a
        ora     $12
        sta     $69,x
        rts

LEA39:  lda     $66
        ora     #$80
        sta     $66
        rts

LEA40:  ldy     #$00
        sty     $13
        sty     $14
        ldy     #$20
        sty     $0C
        rts

LEA4B:  lda     $66
        and     #$7F
        sta     $66
        rts

LEA52:  jsr     LFA00
        cpx     #$21
        bne     LEA52
        cmp     #$DF
        bne     LEA52
        rts

LEA5E:  jsr     LEBDC
        jsr     LEA4B
        lda     #$01
        sta     $64
        lda     #$80
        sta     $60
        lda     #$10
        sta     $63
LEA70:  jsr     LFA00
        cpx     #$23
        bne     LEA70
        cmp     #$BF
        bne     LEA70
        rts

LEA7C:  jsr     LEBCF
        nop
        nop
        nop
LEA82:  jsr     LFA00
        cmp     #$FE
        beq     LEA82
        cpx     #$25
        beq     LEA91
        cpx     #$26
        bne     LEA82
LEA91:  jsr     LF925
        ldy     $12
        sty     $11
        sta     $12
        jsr     LF94B
        ldy     $66
        sty     $65
        ora     #$80
        sta     $66
        lda     #$00
        rts

LEAA8:  cmp     #$FE
        bne     LEAAD
        rts

LEAAD:  cpx     #$25
        beq     LEA91
        cpx     #$26
        beq     LEA91
        rts

LEAB6:  lda     #$00
        sta     $11
        sta     $12
        lda     #$FE
        sta     $66
        sta     $65
        jsr     LFAC5
        rts

LEAC6:  lda     #$84
        sta     $60
        lda     #$00
        sta     $66
LEACE:  jsr     LEBC0
        cmp     #$FE
        beq     LEACE
        cpx     #$25
        beq     LEACE
        cpx     #$26
        beq     LEACE
        cpx     #$20
        bne     LEACE
        cmp     #$DF
        bne     LEACE
        beq     LEB18
        jsr     LEA5E
        jsr     LF06F
        jsr     LFEF4
        beq     LEAF5
        jsr     LF349
LEAF5:  ldy     #$00
        lda     $10
        sec
        sbc     #$80
        sta     ($2A),y
        jsr     LE251
        jmp     LFC0A

        lda     #$00
        sta     $26
        lda     #$90
        sta     $60
        jsr     LE251
        ldy     #$00
        lda     $10
        sta     ($2A),y
        jmp     LFC0A

LEB18:  lda     #$00
        sta     $0457
        jsr     LF214
        lda     $1A
        sta     $18
        lda     $1B
        sta     $19
        lda     #$88
        sta     $60
        lda     #$06
        sta     $61
        jsr     LEBC8
LEB33:  lda     #$0A
        sta     $61
        nop
        nop
        jsr     LEA7C
        lda     #$90
        sta     $60
        lda     #$06
        sta     $61
LEB44:  jsr     LFA00
        cpx     #$21
        bne     LEB58
        cmp     #$DF
        bne     LEB58
        jsr     LF350
        lda     #$80
        sta     $60
        bne     LEB33
LEB58:  cpx     #$20
        beq     LEB62
        jsr     LEAA8
        jmp     LEB44

LEB62:  cmp     #$BF
        bne     LEB44
        jsr     LF350
        lda     #$A0
        sta     $60
        lda     #$03
        sta     $61
        jsr     LEA4B
LEB74:  jsr     LFA00
        cpx     #$21
        bne     LEB74
        cmp     #$EF
        bne     LEB74
        lda     #$02
        sta     $61
        jsr     LEAB6
        ldy     $39
        jsr     LEF6F
        lda     #$00
        sta     $0200
        jsr     LF9A3
        lda     $038E,x
        sta     $15
        lda     $038F,x
        sta     $16
        bne     LEBAB
        lda     $18
        sta     $038E,x
        lda     $19
        sta     $038F,x
        bne     LEBB8
LEBAB:  txa
        pha
        lda     #$8E
        sta     L001C
        lda     #$03
        sta     $1D
        jsr     LF899
LEBB8:  lda     #$A5
        sta     $0200
        jmp     LFC0A

LEBC0:  lda     #$02
        sta     $61
        jsr     LFA00
        rts

LEBC8:  jsr     LEA4B
        jsr     LEA52
        rts

LEBCF:  lda     #$00
        sta     $11
        sta     $12
        lda     #$FE
        sta     $66
        sta     $65
        rts

LEBDC:  ldy     #$80
        sty     $60
        jsr     LFACE
        rts

LEBE4:  lda     $61
        ora     #$30
        sta     $61
        rts

LEBEB:  jsr     LEBCF
        jsr     LEA4B
        rts

LEBF2:  jsr     LE474
        jsr     LEA40
        ldy     #$00
        sty     $27
        rts

LEBFD:  lda     $11
        bne     LEC0A
        lda     $12
        bne     LEC0A
        lda     #$70
        jsr     LF9CC
LEC0A:  jsr     LF350
        ldy     #$01
        sty     $3D
        jsr     LEBEB
        jsr     LEBE4
        rts

LEC18:  lda     $3D
        bne     LEC1F
        jsr     LEBFD
LEC1F:  rts

LEC20:  cpx     #$22
        bne     LEC31
        cmp     #$BF
        bne     LEC31
        ldy     $06
        beq     LEC32
        jsr     LEBF2
        ldx     #$56
LEC31:  rts

LEC32:  jsr     LEC18
        lda     #$0F
        sta     $11
        sta     $12
        jsr     LEBFD
        lda     #$0F
        sta     $11
        nop
        nop
        sta     $12
        lda     #$00
        rts

LEC49:  jsr     LEF51
        nop
        nop
        nop
        lda     #$00
        sta     $3D
        rts

LEC54:  jsr     LFA00
        cpx     #$20
        bne     LEC54
        cmp     #$EF
        bne     LEC54
        rts

LEC60:  jsr     LFBCF
        jsr     LE829
LEC66:  lda     #$3E
        sta     $65
        lda     #$76
        sta     $66
        lda     #$01
        sta     $60
        jsr     LEC54
        lda     #$20
        sta     $61
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
        ldx     #$FF
LEC89:  ldy     #$FF
LEC8B:  dey
        bne     LEC8B
        dex
        bne     LEC89
        jsr     LEF7D
        jsr     LE83A
        rts

LEC98:  jsr     LE829
        lda     #$60
        sta     $62
        jsr     LF600
        lda     #$00
        sta     $27
        ldy     #$20
        sty     $0C
        dey
        sty     $04
        sty     $06
        jsr     LE83A
        rts

LECB3:  jsr     LE829
        lda     #$88
        sta     $60
        lda     #$18
        sta     $61
LECBE:  jsr     LFA00
        cpx     #$21
        bne     LECBE
        cmp     #$BF
        bne     LECBE
        lda     #$28
        sta     $61
        jsr     LEAB6
        jsr     LF06F
        jsr     LFF13
        beq     LECDC
        jsr     LEF98
        rts

LECDC:  lda     #$34
        sta     $20
        sta     $21
        jsr     LF54B
        ldy     #$01
        sty     $05
        dey
        sty     $0D
        jsr     LEF43
        sty     $04
        sty     $26
        sty     $06
        jsr     LE83A
        rts

LECF9:  lda     #$84
        sta     $60
        lda     #$08
        sta     $61
        jsr     LEF90
LED04:  jsr     LFA00
        cmp     #$FE
        beq     LED04
        cpx     #$25
        beq     LED13
        cpx     #$26
        bne     LED36
LED13:  jsr     LEA5E
        jmp     LE147

        jsr     L2185
        jsr     LF06F
        jsr     LF0F5
        lda     #$00
        sta     $26
        lda     #$90
        sta     $60
        jsr     LF9F0
        ldy     #$00
        lda     $24
        sta     ($2C),y
        jmp     LFC0A

LED36:  cpx     #$20
        bne     LED04
        cmp     #$DF
        bne     LED04
        lda     #$00
        jsr     LEF3C
        jsr     LF214
        lda     $1A
        sta     $18
        lda     $1B
        sta     $19
        lda     #$88
        sta     $60
        lda     #$18
        sta     $61
        lda     #$40
        sta     $63
        lda     #$10
        sta     $62
LED5E:  jsr     LFA00
        cpx     #$21
        bne     LED69
        cmp     #$BF
        beq     LED92
LED69:  cpx     #$23
        bne     LED7D
        cmp     #$7F
        bne     LED7D
        lda     $39
        sta     $3E
        lda     $63
        ora     #$80
        sta     $63
        bne     LED5E
LED7D:  cpx     #$20
        bne     LED8B
        cmp     #$DF
        bne     LED8B
        jsr     LECB3
        clc
        bcc     LED5E
LED8B:  jsr     LEC20
        bne     LED5E
        beq     LED95
LED92:  jsr     LEC49
LED95:  lda     #$90
        sta     $60
        lda     $61
        ora     #$58
        sta     $61
        lda     #$40
        sta     $64
        lda     $63
        ldx     $3E
        jsr     LE2AB
        nop
        sta     $63
        jsr     LEF85
        cpx     #$20
        bne     LEE2D
        cmp     #$BF
        bne     LEE2D
        jsr     LEC18
        jsr     LE829
        jsr     LEBEB
        lda     #$A0
        sta     $60
        lda     #$0C
        sta     $61
        lda     #$00
        sta     $62
LEDCD:  jsr     LFA00
        cpx     #$21
        bne     LEDD8
        cmp     #$DF
        beq     LEDE3
LEDD8:  cpx     #$22
        bne     LEDCD
        cmp     #$EF
        bne     LEDCD
        jmp     LEDCD

LEDE3:  lda     #$08
        sta     $61
        jsr     LEF49
        lda     $10
        sec
        sbc     #$80
        ldy     #$00
        sta     ($1A),y
        ldy     $39
        jsr     LEF6F
        lda     #$00
        sta     $0200
        jsr     LF9A3
        lda     $02C8,x
        sta     $15
        lda     $02C9,x
        sta     $16
        bne     LEE18
        lda     $18
        sta     $02C8,x
        lda     $19
        sta     $02C9,x
        bne     LEE25
LEE18:  txa
        pha
        lda     #$C8
        sta     L001C
        lda     #$02
        sta     $1D
        jsr     LF899
LEE25:  lda     #$A5
        sta     $0200
        jmp     LFC0A

LEE2D:  cpx     #$23
        bne     LEE72
        cmp     #$7F
        bne     LEE72
        jsr     LEC18
        lda     $39
        sta     $3E
        lda     $63
        ora     #$C0
        sta     $63
LEE42:  lda     $27
        bne     LEE4C
        jsr     LF55D
        jmp     LED95

LEE4C:  bmi     LEE6C
        cmp     #$10
        bne     LEE58
        jsr     LEC98
        clc
        bcc     LEE42
LEE58:  cmp     #$01
        beq     LEE62
LEE5C:  jsr     LEBF2
        clc
        bcc     LEE42
LEE62:  lda     $0D
        beq     LEE5C
        lda     #$00
        sta     $27
        beq     LEE42
LEE6C:  jsr     LEC60
        clc
        bcc     LEE42
LEE72:  jsr     LEC20
        beq     LEE42
        cpx     #$21
        bne     LEEB7
        cmp     #$7F
        bne     LEEB7
        jsr     LEC18
        nop
        jsr     LEF64
        nop
        ldy     $39
        sta     ($1A),y
        jsr     LE249
        nop
        beq     LEE92
        dey
LEE92:  lda     ($1A),y
        cmp     #$FF
        beq     LEEAF
        jsr     LFEBC
        lda     $11
        jsr     LF4B5
        sta     $65
        lda     $12
        jsr     LF4BF
LEEA7:  sta     $66
        ldy     #$66
        sty     $3D
LEEAD:  bne     LEE42
LEEAF:  jsr     LFEBC
        nop
        lda     #$67
        bne     LEEA7
LEEB7:  cpx     #$21
        bne     LEED9
        cmp     #$BF
        bne     LEED9
        jsr     LEC18
        lda     #$80
        sta     $60
        lda     #$28
        sta     $61
        lda     #$00
        sta     $62
        sta     $63
        sta     $64
        jsr     LEC49
LEED5:  lda     #$11
        bne     LEEAD
LEED9:  cpx     #$22
        bne     LEF1A
        cmp     #$7F
        bne     LEF1A
        jsr     LEC18
        lda     #$CC
        sta     $20
        sta     $21
        lda     $1A
        sta     $2C
        lda     $1B
        sta     $2D
        ldy     $39
        cpy     #$02
        bne     LEF04
        lda     #$00
        sta     $11
        sta     $12
        jsr     LEC60
        clc
        bcc     LEED5
LEF04:  ldy     #$00
        sty     $0E
        iny
        sty     $0D
        sty     $26
        sty     $05
        ldy     #$20
        sty     $0C
        dey
        sty     $04
        sty     $06
        bne     LEEAD
LEF1A:  cpx     #$20
        bne     LEF28
        cmp     #$DF
        bne     LEF28
        jsr     LECB3
        clc
        bcc     LEED5
LEF28:  cpx     #$24
        bne     LEF30
        cmp     #$7F
        beq     LEF36
LEF30:  jsr     LEAA8
        clc
        bcc     LEED5
LEF36:  jsr     LEFA0
        clc
        bcc     LEED5
LEF3C:  sta     $0457
        jsr     LEA4B
        rts

LEF43:  sty     $0E
        sty     $27
        dey
        rts

LEF49:  lda     #$00
        sta     $62
        jsr     LEAB6
        rts

LEF51:  jsr     LFB84
        lda     #$80
        sta     $60
        lda     #$28
        sta     $61
        jsr     LEA7C
        lda     #$10
        sta     $62
        rts

LEF64:  ldy     $39
        cpy     #$02
        beq     LEF6C
        dec     $39
LEF6C:  lda     #$00
        rts

LEF6F:  cpy     #$02
        beq     LEF78
        iny
        jsr     LF879
        rts

LEF78:  lda     #$5F
        jsr     LF9CC
LEF7D:  jsr     LEBCF
        lda     #$00
        sta     $27
        rts

LEF85:  lda     $01
        beq     LEF8C
        ldx     #$30
        rts

LEF8C:  jsr     LE2EC
        rts

LEF90:  jsr     LEA39
        lda     #$90
        sta     $3D
        rts

LEF98:  lda     #$01
        sta     $64
        jsr     LEC66
        rts

LEFA0:  jsr     LEC18
        jsr     LE21D
        lda     #$81
        sta     $64
        jsr     LEBCF
LEFAD:  lda     #$00
        sta     $63
        jsr     LFA00
LEFB4:  jsr     LEAA8
        jsr     LF9A3
        lsr     a
        sta     $3F
        beq     LEFAD
        lda     #$01
        sta     $63
        jsr     LFA00
        cpx     #$23
        bne     LEFB4
        cmp     #$EF
        bne     LEFB4
        ldy     $3E
        bne     LEFD7
        ldy     $39
        dey
        sty     $3E
LEFD7:  cpy     $39
        bpl     LEFF4
        jsr     LF4C6
        beq     LEFF4
        nop
LEFE1:  tya
        pha
        lda     ($1A),y
        jsr     LF203
        pla
        tay
        iny
        cpy     $3D
        bne     LEFE1
        ldy     $3E
        dex
        bne     LEFE1
LEFF4:  jsr     LF356
        sta     $3E
        jsr     LEBEB
        jsr     LE83A
        rts

LF000:  jsr     LFBCF
        lda     #$00
        sta     $06
        tax
LF008:  sta     $11,x
        inx
        cpx     #$58
        bne     LF008
        lda     $10
        sta     $0B
        lda     #$01
        sta     $05
        sta     $64
        ldx     #$FF
        stx     $04
        lda     #$15
        sta     $61
        rts

LF022:  lda     #$00
        sta     $62
        jsr     LEA7C
LF029:  clc
        lda     $11
        adc     $12
        beq     LF022
        lda     #$41
        sta     $62
LF034:  jsr     LFA00
LF037:  jsr     LEAA8
        beq     LF029
        cpx     #$22
        bne     LF034
        cmp     #$EF
        bne     LF045
        rts

LF045:  cmp     #$7F
        bne     LF034
        lda     #$33
        jmp     LE4CA

LF04E:  ldy     #$00
        sty     $63
        jsr     LF037
        rts

LF056:  txa
        pha
        lda     $0201
        cmp     #$06
        bne     LF061
        sta     $35
LF061:  lda     $014D
        bne     LF069
        jsr     LFBF2
LF069:  tya
        jmp     LFDC0

        nop
        nop
LF06F:  lda     $11
        asl     a
        asl     a
        asl     a
        asl     a
        ora     $12
        rts

LF078:  jsr     LF000
        lda     #$08
        sta     $60
        lda     #$00
        sta     $0E
        lda     $0457
        beq     LF091
        nop
        lda     #$40
        sta     $62
        lda     #$10
        sta     $63
LF091:  jsr     LFA00
        cpx     #$21
        bne     LF0BC
        cmp     #$BF
        bne     LF0BC
        lda     #$00
        sta     $63
        lda     #$20
        sta     $61
        jmp     LE567

LF0A7:  lda     #$33
        sta     $20
        jsr     LF06F
LF0AE:  jsr     LFF13
        beq     LF0B6
        jsr     LF672
LF0B6:  jsr     LF54B
LF0B9:  jmp     LF60E

LF0BC:  jmp     LF234

        nop
        nop
        nop
        nop
        nop
LF0C4:  lda     #$08
        sta     $61
        lda     #$80
        sta     $66
        lda     #$01
        sta     $62
        lda     #$10
        sta     $63
LF0D4:  jsr     LFA00
        cpx     #$22
        bne     LF111
        cmp     #$EF
        bne     LF111
        lda     #$02
        sta     $62
        lda     $63
        and     #$20
        sta     $63
        jsr     LE44D
        lda     #$00
        sta     $26
        jsr     LF06F
        sta     $29
LF0F5:  jsr     LF373
        nop
        nop
        ldy     #$02
        sty     $0D
        lda     ($2C),y
        cmp     #$FF
        bne     LF0AE
        lda     #$01
        sta     $0D
        ldy     #$1F
        sty     $04
        iny
        sty     $0C
        bne     LF0B9
LF111:  cpx     #$23
        bne     LF121
        cmp     #$BF
        bne     LF121
        lda     #$20
        sta     $63
        sta     $20
        bne     LF0D4
LF121:  cmp     #$FE
        beq     LF0D4
        cpx     #$25
        beq     LF12D
        cpx     #$26
        bne     LF0D4
LF12D:  ldy     #$00
        sty     $62
        ldy     #$80
        sty     $66
        jsr     LE454
        jmp     LF165

LF13B:  lda     $38
        beq     LF147
        lda     $10
        sta     $0B
        lda     #$01
        sta     $07
LF147:  lda     #$01
        sta     $27
        jmp     LFE3C

        lda     #$00
        sta     $11
        sta     $12
        sta     $63
        lda     #$FE
        sta     $66
        sta     $65
        rts

        ldy     #$00
        sty     $63
        jsr     LF903
        rts

LF165:  jsr     LF06F
        jmp     LF0F5

LF16B:  txa
        pha
        jsr     LFDE5
        jsr     LFF8C
        jsr     LF54B
        pla
        tax
        ldy     a:$40,x
LF17B:  cpx     #$00
        beq     LF182
LF17F:  jmp     LFDBD

LF182:  lda     $0D
        bne     LF17F
        jmp     LE752

        .byte   $F5
LF18A:  lda     $27
        cmp     #$01
        bne     LF17F
LF190:  lda     #$00
        sta     $06
        jmp     LE774

LF197:  ldx     #$00
        jsr     LFA2E
        ldy     #$00
        lda     ($2E),y
        rts

LF1A1:  jsr     LE829
        lda     #$80
        sta     $60
        lda     #$20
        sta     $61
        rts

LF1AD:  jsr     LF1A1
        lda     $14
        beq     LF1B9
        lda     #$08
LF1B6:  sta     $62
        rts

LF1B9:  lda     #$02
        bne     LF1B6
        brk
LF1BE:  cpx     #$22
        bne     LF1D0
        cmp     #$BF
        bne     LF1D0
        lda     #$00
        rts

        nop
LF1CA:  lda     #$31
        rts

        lda     #$00
        rts

LF1D0:  jmp     LE5CD

        nop
LF1D4:  cpx     #$00
        bne     LF1CA
        ldx     $02
        inx
        lda     #$00
        nop
        sta     $29
        bne     LF1CA
LF1E2:  brk
        ora     ($02,x)
        .byte   $03
        .byte   $04
        ora     $06
        .byte   $07
        php
        ora     #$10
        ora     ($12),y
        .byte   $13
        .byte   $14
        ora     $16,x
        .byte   $17
        clc
        ora     $2120,y
        .byte   $22
        .byte   $23
        bit     $25
        rol     $27
        plp
        and     #$30
        and     ($32),y
LF203:  ldy     $39
        sta     ($1A),y
        iny
        cpy     #$FF
        beq     LF20F
        sty     $39
        rts

LF20F:  lda     #$79
        jsr     LF9CC
LF214:  lda     $0202
        sta     $1A
        lda     $0203
        sta     $1B
        lda     #$00
        sta     $39
        jsr     LF203
        jsr     LF203
        ldy     $1B
        cpy     #$20
        beq     LF22F
        rts

LF22F:  lda     #$33
        jsr     LF9CC
LF234:  cpx     #$21
        bne     LF23F
        cmp     #$DF
        bne     LF23F
        jmp     LF0C4

LF23F:  jmp     LF330

LF242:  lda     #$00
        sta     $62
        nop
        jsr     LF214
        lda     $1A
        sta     $0456
        lda     $1B
        sta     $0457
        nop
        nop
        lda     #$10
        sta     $63
LF25A:  lda     #$02
        sta     $61
        jsr     LEBCF
        nop
LF262:  jsr     LFA00
        cpx     #$23
        bne     LF275
        cmp     #$BF
        bne     LF275
        lda     #$20
        sta     $63
        sta     $21
        bne     LF262
LF275:  cmp     #$FE
        beq     LF262
        cpx     #$25
        beq     LF281
        cpx     #$26
        bne     LF262
LF281:  ldy     #$00
        sty     $12
        sty     $63
        jsr     LF9F5
        jsr     LF350
        lda     #$03
        sta     $61
        lda     #$40
        sta     $62
LF295:  jsr     LF33B
        cpx     #$21
        bne     LF2A0
        jmp     LF365

        nop
LF2A0:  cpx     #$22
        bne     LF295
        cmp     #$7F
        bne     LF295
        lda     $21
        bne     LF2B2
        lda     #$00
        ldy     #$00
        sta     ($1A),y
LF2B2:  jsr     LFBDC
        nop
        lda     $1B
        sta     $31
        ldy     #$02
        sty     $0F
        lda     ($30),y
        jsr     LFEF4
        beq     LF2C8
        jsr     LF349
LF2C8:  ldy     #$02
        sty     $0E
        lda     ($2A),y
        jmp     LF0F5

LF2D1:  cpx     #$22
        bne     LF2E8
        cmp     #$7F
        bne     LF2E8
        lda     $0457
        sta     $1B
        beq     LF319
LF2E0:  lda     $0456
        sta     $1A
        jmp     LF35E

LF2E8:  cpx     #$23
        bne     LF30E
        cmp     #$BF
        bne     LF30E
        lda     $0457
        sta     $1B
        beq     LF319
        lda     #$20
        sta     $63
        sta     $21
        jsr     LF4F7
        nop
LF301:  jsr     LFA00
        cmp     #$7F
        bne     LF301
        cpx     #$22
        bne     LF301
        beq     LF2E0
LF30E:  cpx     #$24
        bne     LF326
        cmp     #$BF
        bne     LF31C
        nop
        nop
        nop
LF319:  jmp     LF091

LF31C:  cmp     #$DF
        bne     LF326
        nop
        nop
        nop
        jmp     LF091

LF326:  cmp     #$FE
        bne     LF319
        jsr     LFA40
        jmp     LF091

LF330:  cpx     #$21
        bne     LF2D1
        cmp     #$EF
        bne     LF2D1
        jmp     LF242

LF33B:  lda     $66
        and     #$7F
        sta     $66
        lda     #$00
        sta     $64
        jsr     LFA00
        rts

LF349:  lda     #$84
        sta     $27
        jsr     LF672
LF350:  jsr     LF06F
        jsr     LF203
LF356:  lda     #$00
        jsr     LF203
        dec     $39
        rts

LF35E:  lda     #$00
        sta     $61
        jmp     LF2B2

LF365:  cmp     #$EF
        beq     LF36C
        jmp     LF2A0

LF36C:  ldy     #$00
        sty     $62
        jmp     LF25A

LF373:  jsr     LFED5
        bne     LF379
        rts

LF379:  lda     #$82
        sta     $27
        jmp     LF672

LF380:  ldy     #$01
        sty     $17
        lda     #$40
        sta     $63
LF388:  jsr     LFA00
        cpx     #$23
        bne     LF388
        cmp     #$7F
        bne     LF388
        jsr     LF4A2
        nop
        inc     $17
        ldy     $17
        lda     ($1E),y
        bne     LF3A6
        jmp     LFC0A

        nop
        nop
        nop
        nop
LF3A6:  cmp     #$FF
        bne     LF3B6
        nop
        nop
        nop
        nop
        nop
        nop
        ldx     #$20
        nop
        nop
        nop
        nop
LF3B6:  jsr     LE6E7
        lda     $11
        jsr     LF4B5
        sta     $65
        lda     $12
        jsr     LF4BF
        sta     $66
        lda     $39
        sta     $61
        clc
        bcc     LF388
LF3CE:  lda     #$80
        sta     $66
        lda     #$00
        sta     $63
        jsr     LF49A
        jsr     LF06F
        rts

LF3DD:  jsr     LFA25
        jsr     LFBCF
        jsr     LFB84
        lda     $0457
        beq     LF3EF
        lda     #$40
        sta     $63
LF3EF:  lda     #$02
        sta     $60
        lda     #$15
        sta     $61
LF3F7:  jsr     LE189
        cpx     #$21
        bne     LF423
        cmp     #$BF
        bne     LF423
        lda     #$20
        sta     $61
LF406:  jsr     LE1B7
        jmp     LE699

        beq     LF411
        jsr     LF672
LF411:  lda     $63
        and     #$3F
        sta     $63
        lda     $66
        and     #$7F
        sta     $66
LF41D:  jsr     LE205
        clc
        bcc     LF41D
LF423:  cpx     #$21
        bne     LF450
        cmp     #$EF
        bne     LF450
        lda     #$02
        sta     $61
        jsr     LE1EB
        jsr     LFEF4
        beq     LF43E
        lda     #$84
        sta     $27
        jsr     LF672
LF43E:  lda     $2A
        sta     $1E
        lda     $2B
        sta     $1F
        lda     #$0A
        sta     $39
LF44A:  jsr     LF380
        jmp     LF411

LF450:  cpx     #$23
        bne     LF471
        cmp     #$7F
        bne     LF471
        lda     $0457
        beq     LF3F7
        lda     #$80
        sta     $63
        lda     $0456
        sta     $1E
        lda     $0457
        sta     $1F
        lda     #$02
        sta     $39
        bne     LF44A
LF471:  cmp     #$DF
LF473:  bne     LF3F7
        cpx     #$21
        bne     LF473
        lda     #$08
        sta     $61
        jsr     LE1D1
        jsr     LFED5
        beq     LF48C
        lda     #$82
        sta     $27
        jsr     LF672
LF48C:  lda     $2C
        sta     $1E
        lda     $2D
        sta     $1F
        jsr     LE49F
        nop
        bne     LF44A
LF49A:  jsr     LFAC5
        lda     #$01
        sta     $64
        rts

LF4A2:  lda     #$00
        sta     $62
        sta     $65
        sta     $66
        ldx     #$0F
LF4AC:  ldy     #$FF
LF4AE:  dey
        bne     LF4AE
        dex
        bne     LF4AC
        rts

LF4B5:  cmp     #$0F
        bne     LF4BB
        lda     #$05
LF4BB:  jsr     LF94B
        rts

LF4BF:  cmp     #$0F
        bne     LF4BB
        lda     #$67
        rts

LF4C6:  lda     $39
        sta     $3D
        ldx     $3F
        dex
        rts

LF4CE:  lda     #$80
        sta     $60
        lda     #$20
        sta     $61
        jsr     LEBCF
        lda     $03
        ldx     $02
        jsr     LFACE
        rts

LF4E1:  jsr     LE829
        jsr     LFA92
        jsr     LE83A
        ldx     #$30
        lda     #$FF
        rts

LF4EF:  jsr     LFA25
        lda     #$00
        sta     $68
        rts

LF4F7:  lda     #$40
        sta     $62
        lda     #$00
        sta     $61
        rts

LF500:  sta     $32
        sty     $33
        ldx     #$00
LF506:  ldy     $68,x
        beq     LF536
        tya
        and     #$C0
        cmp     #$80
        bne     LF536
        tya
        and     #$3F
        sta     $34
        pla
        pha
        cmp     $34
        beq     LF520
        inx
LF51D:  inx
        bne     LF506
LF520:  inx
        ldy     $68,x
        tya
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        cmp     $33
        bne     LF51D
        tya
        and     #$0F
        tay
        lda     LF53F,y
        tax
        bne     LF538
LF536:  ldx     #$50
LF538:  lda     $32
        ldy     $33
        jmp     LFDC7

LF53F:  .byte   $0F
        clc
        jsr     L3028
        rti

        bvc     LF5B7
        ldy     #$FF
        .byte   $FF
        nop
LF54B:  lda     $0C
        cmp     #$20
        bne     LF59B
LF551:  ldx     #$04
        stx     $35
LF555:  lda     $13
        beq     LF55D
        lsr     $0B
        ror     $0A
LF55D:  lda     $11
        jsr     LF4B5
        sta     $65
        lda     $12
        jsr     LF4BF
        ldy     $66
        sta     $66
        tya
        and     #$80
        ora     $66
        sta     $66
        lda     $63
        ldy     $13
        beq     LF57E
        ora     #$20
        bne     LF580
LF57E:  and     #$DF
LF580:  sta     $63
        lda     $62
        and     #$F5
        ldy     $0C
        cpy     #$20
        bne     LF58F
LF58C:  jmp     LE29A

LF58F:  ldy     $14
        bne     LF597
        ora     #$02
        bne     LF58C
LF597:  ora     #$08
        bne     LF58C
LF59B:  ldx     $14
        beq     LF551
        cmp     #$06
        bmi     LF5B3
        jsr     LF5C8
        lsr     $0B
        ror     $0A
LF5AA:  tax
        lda     LF5D0,x
        sta     $35
        clc
        bcc     LF555
LF5B3:  cmp     #$02
        bne     LF5BE
LF5B7:  lsr     $0B
        ror     $0A
        clc
        bcc     LF5AA
LF5BE:  cmp     #$01
        beq     LF5AA
        jsr     LF5C8
        clc
        bcc     LF5AA
LF5C8:  lsr     $0B
        ror     $0A
        lsr     $0B
        ror     $0A
LF5D0:  rts

        .byte   $80
        .byte   $80
        lda     #$7F
        adc     $AA
        sta     ($7F),y
        bvs     LF640
        .byte   $5C
        .byte   $54
        eor     $4348
        .byte   $3F
        .byte   $3B
        sec
        and     $32,x
        bmi     LF615
        bit     $282A
        .byte   $27
        and     $24
        .byte   $22
        and     ($20,x)
        .byte   $20
        brk
LF5F2:  bne     *+9
        lda     #$06
        ldx     #$1F
        jmp     LFFE2

        rts

        nop
        nop
        nop
        nop
LF600:  jsr     LFA00
        cpx     #$22
        bne     LF600
        cmp     #$7F
        bne     LF600
        lda     #$FF
        rts

LF60E:  ldy     #$01
        sty     $64
        dey
        sty     $62
LF615:  nop
        nop
        lda     $0D
        nop
        nop
        lda     #$90
        sta     $62
        nop
        nop
        nop
        nop
        nop
        ldy     #$01
        sty     $05
        sty     $06
LF62A:  ldx     $01
        bne     LF63F
        jsr     LE306
        jsr     LF1BE
        nop
        nop
        nop
        bne     LF62A
        nop
        jsr     LF6D5
        bne     LF62A
LF63F:  .byte   $A5
LF640:  .byte   $27
        beq     LF62A
        bmi     LF672
        cmp     #$10
        beq     LF64D
        cmp     #$20
        bne     LF65D
LF64D:  jsr     LE62C
        lda     #$60
        sta     $62
        lda     #$01
        sta     $64
        jsr     LE462
        bne     LF60E
LF65D:  cmp     #$01
        beq     LF664
        jmp     LE4D2

LF664:  lda     $0D
        bne     LF66C
        jmp     LE5F4

        nop
LF66C:  lda     #$00
        sta     $27
        beq     LF62A
LF672:  jsr     LFB84
        lda     #$3E
        sta     $65
        lda     #$76
        sta     $66
        lda     #$01
        sta     $60
        sta     $64
LF683:  jsr     LFA00
        cpx     #$20
        bne     LF683
        cmp     #$EF
        bne     LF683
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
        lda     #$00
        sta     $60
        ldx     $27
        cpx     #$90
        bne     LF6B4
        lda     #$4F
        sta     $65
        lda     #$6D
        sta     $66
LF6AE:  jsr     LFA00
        clc
        bcc     LF6AE
LF6B4:  cpx     #$84
        bne     LF6BE
        lda     #$02
LF6BA:  sta     $61
        bne     LF6AE
LF6BE:  cpx     #$82
        bne     LF6C6
        lda     #$08
        bne     LF6BA
LF6C6:  lda     #$20
        bne     LF6BA
LF6CA:  jsr     LF600
        ldx     #$00
        stx     $28
        stx     $27
        inx
        rts

LF6D5:  lda     $62
        jsr     LE6FE
        nop
        lda     #$FF
        sta     $28
        rts

        nop
        .byte   $AB
        .byte   $BF
        .byte   $1F
        .byte   $BF
        .byte   $9F
        .byte   $1B
        .byte   $AF
        .byte   $BF
        .byte   $D7
        sbc     $DFFF,x
LF6ED:  cpx     $0C
        bne     LF6F6
        lda     #$FF
        sta     $8010,x
LF6F6:  rts

LF6F7:  dey
        lda     ($1E),y
        cmp     $15
        bcc     LF720
        bcs     LF70F
        ldy     #$01
        lda     ($1E),y
        cmp     $16
        bcc     LF722
        beq     LF6F7
        dey
        nop
        nop
        nop
        nop
LF70F:  sec
        lda     ($1E),y
        sbc     $17
        sta     ($1E),y
        bcs     LF720
        iny
        lda     ($1E),y
        tax
        dex
        txa
        sta     ($1E),y
LF720:  ldy     #$01
LF722:  jmp     LF76B

LF725:  lda     #$F8
        sta     $1D
        lda     #$E2
        sta     L001C
        jsr     LF751
        lda     #$58
        sta     $0202
        lda     #$04
        sta     $0203
        rts

LF73B:  sec
        lda     $0202
        sbc     $17
        sta     $0202
        bcs     LF749
        dec     $0203
LF749:  lda     #$F7
        sta     $1D
        lda     #$00
        sta     L001C
LF751:  lda     #$02
        sta     $1F
        lda     #$04
        sta     $1E
        ldy     #$01
LF75B:  lda     ($1E),y
        bne     LF768
        dey
        lda     ($1E),y
        bne     LF768
        ldy     #$01
        bne     LF76B
LF768:  jmp     (L001C)

LF76B:  clc
        inc     $1E
        inc     $1E
        lda     $1E
        bne     LF776
        inc     $1F
LF776:  lda     #$04
        cmp     $1F
        bne     LF75B
        lda     #$55
        cmp     $1E
        bpl     LF75B
        lda     #$00
        sta     $0456
        sta     $0457
        rts

LF78B:  ldx     $24
LF78D:  bpl     LF79F
        txa
        eor     #$FF
        sta     $25
        inc     $25
        sec
        tya
        sbc     $25
        bcs     LF79E
        lda     #$20
LF79E:  rts

LF79F:  stx     $25
        clc
        tya
        adc     $25
        bcc     LF79E
        lda     #$F0
        bne     LF79E
        nop
        nop
        nop
        nop
        lda     #$00
        sta     $63
        lda     $0B
        ldx     $14
        beq     LF7BC
        jsr     LF7D6
LF7BC:  ldx     $13
        beq     LF7C5
        lsr     a
        ldx     #$20
        stx     $63
LF7C5:  sta     $0B
        lda     $11
        jsr     LF94B
        sta     $65
        lda     $12
        jsr     LF94B
        sta     $66
        rts

LF7D6:  lda     #$91
        sta     $62
        lda     $0B
        rts

LF7DD:  lda     $0201
        beq     LF7E5
        jsr     LFBF2
LF7E5:  rts

LF7E6:  lda     $0201
        beq     LF7EE
        jsr     LFA40
LF7EE:  rts

        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
LF7F8:  bne     LF7FD
        jmp     LFD8E

LF7FD:  jmp     LFDDD

LF800:  lda     $0202
        sta     $1A
        sta     $18
        lda     $0203
        sta     $1B
        sta     $19
        ldx     #$21
        ldy     #$00
LF812:  dex
        beq     LF81C
        lda     $3F,x
        bne     LF812
        iny
        bne     LF812
LF81C:  cpy     #$11
        bpl     LF848
        jsr     LF836
        ldx     #$00
        ldy     #$00
        sta     ($1A),y
        iny
LF82A:  lda     $40,x
        sta     ($1A),y
        iny
        inx
        cpx     $0C
        bmi     LF82A
        bpl     LF86A
LF836:  ldy     $0C
        dey
        tya
        ldy     $14
        beq     LF840
        ora     #$80
LF840:  ldy     $13
        bne     LF845
        rts

LF845:  ora     #$40
        rts

LF848:  jsr     LF836
        nop
        nop
        ora     #$20
        ldy     #$00
        sta     ($1A),y
        iny
        ldx     #$00
LF856:  lda     $40,x
        beq     LF865
        pha
        txa
        ora     #$C0
        sta     ($1A),y
        iny
        pla
        sta     ($1A),y
        iny
LF865:  inx
        cpx     $0C
        bne     LF856
LF86A:  ldx     #$00
LF86C:  lda     $68,x
        beq     LF876
        sta     ($1A),y
        iny
        inx
        bne     LF86C
LF876:  sta     ($1A),y
        iny
LF879:  clc
        tya
        adc     $1A
        sta     $1A
        bcc     LF883
        inc     $1B
LF883:  jsr     LF9B8
        rts

LF887:  ldy     #$00
        lda     ($15),y
        iny
        tax
        and     #$20
        bne     LF89B
        txa
        and     #$1F
        tay
        iny
        iny
        bne     LF89B
LF899:  ldy     #$02
LF89B:  lda     ($15),y
        beq     LF8A2
        iny
        bne     LF89B
LF8A2:  iny
        sty     $17
        pla
        tax
        pla
        tay
        pla
        sta     $22
        tya
        pha
        txa
        pha
        ldy     $22
        lda     $18
        sta     (L001C),y
        iny
        lda     $19
        sta     (L001C),y
        ldx     #$00
        ldy     $17
        lda     $15
        sta     $1E
        lda     $16
        sta     $1F
LF8C7:  lda     ($1E),y
        sta     ($1E,x)
        inc     $1E
        lda     $1E
        bne     LF8D3
        inc     $1F
LF8D3:  lda     $1F
        cmp     $1B
        bne     LF8C7
        lda     $1E
        cmp     $1A
        bne     LF8C7
        jmp     LF73B

        ldy     #$00
        tya
        sta     ($1E),y
        iny
        sta     ($1E),y
        jmp     LF76B

LF8ED:  jsr     LF1A1
        lda     #$80
        sta     $62
        rts

LF8F5:  jsr     LF1A1
        lda     #$08
        sta     $63
        rts

        nop
        nop
        nop
LF900:  jsr     LFA00
LF903:  cmp     #$FE
        beq     LF900
        cpx     #$25
        beq     LF921
        cpx     #$26
        beq     LF919
        cpx     #$24
        bne     LF900
        cmp     #$7F
        bne     LF900
        sec
LF918:  rts

LF919:  tay
        eor     #$FF
        and     #$1F
        bne     LF900
        tya
LF921:  clc
        bcc     LF918
        nop
LF925:  cpx     #$26
        bne     LF93C
        cmp     #$7F
        bne     LF931
        lda     #$09
        bne     LF93B
LF931:  cmp     #$BF
        bne     LF939
        lda     #$08
        bne     LF93B
LF939:  lda     #$00
LF93B:  rts

LF93C:  eor     #$FF
        beq     LF939
        ldx     #$08
LF942:  dex
        asl     a
        bcc     LF942
        txa
        sec
        bcs     LF93B
        nop
LF94B:  tay
        lda     LF951,y
        tax
        rts

LF951:  ror     $6D30,x
        adc     $5B33,y
        .byte   $5F
        bvs     LF9D9
        .byte   $73
        nop
        brk
        nop
LF95E:  lda     #$00
        sta     $0457
        nop
        nop
        jsr     LFBCF
        lda     #$00
        sta     $0200
        jsr     LF9A3
        lda     $0202,x
        sta     $15
        lda     $0203,x
        sta     $16
        txa
        pha
        jsr     LF800
        lda     $16
        bne     LF995
        pla
        tax
LF985:  lda     $18
        sta     $0202,x
        lda     $19
        sta     $0203,x
LF98F:  lda     #$A5
        sta     $0200
        rts

LF995:  lda     #$02
        sta     L001C
        lda     #$02
        sta     $1D
        jsr     LF887
        clc
        bcc     LF98F
LF9A3:  lda     $11
        tax
        lda     LE264,x
        clc
        adc     $12
        asl     a
        tax
        rts

        nop
        brk
        asl     a
        .byte   $14
        asl     $3228,x
        .byte   $3C
        brk
LF9B8:  lda     $1B
        cmp     #$20
        bcs     LF9C7
        sta     $0203
        lda     $1A
        sta     $0202
        rts

LF9C7:  lda     #$30
        jsr     LE480
LF9CC:  tay
        jsr     LFB84
        tya
        sta     $66
        lda     #$4F
        sta     $65
        lda     #$01
LF9D9:  sta     $64
        lsr     a
        sta     $06
        nop
        nop
LF9E0:  jsr     LFA00
        clc
        bcc     LF9E0
LF9E6:  lda     #$00
        sta     $11
        sta     $12
        jsr     LF900
        rts

LF9F0:  lda     #$7E
        jsr     LF9CC
LF9F5:  sty     $11
        sty     $65
        sty     $66
        jsr     LFACE
        rts

        nop
LFA00:  ldx     $01
        bne     LFA00
        lda     #$02
        sta     $01
        lda     $02
        cmp     #$20
        bpl     LFA15
        lda     $03
        eor     #$FF
        ldx     #$00
LFA14:  rts

LFA15:  tax
        lda     $03
        cmp     #$EF
        bne     LFA14
        cpx     #$24
        bne     LFA14
        nop
        nop
        jmp     LFA83

LFA25:  nop
LFA26:  ldx     #$00
        stx     $06
        dex
        stx     $04
        inx
LFA2E:  txa
LFA2F:  sta     $40,x
        inx
        cpx     #$20
        bne     LFA2F
        rts

        nop
LFA38:  ldx     $02
        eor     $40,x
        sta     $40,x
        rts

        nop
LFA40:  lda     $7000
        and     #$02
        beq     LFA40
        stx     $7001
        rts

LFA4B:  ldx     $7001
        rts

LFA4F:  lda     $10
        bmi     LFA56
LFA53:  jmp     LE763

LFA56:  cmp     #$E0
        bmi     LFA53
        lda     #$E0
        sta     $10
        bne     LFA53
LFA60:  stx     $014F
        lda     $0201
        cmp     #$06
        jmp     LF7F8

        nop
        nop
        nop
        nop
        ldy     #$10
LFA71:  dey
        bne     LFA71
        rts

        nop
LFA76:  lda     #$03
        sta     $7000
        lda     #$95
        sta     $7000
        jmp     LFB00

LFA83:  lda     $014E
        bne     LFA8D
        ldx     #$FF
        jsr     LFA40
LFA8D:  jmp     LE623

        nop
        nop
LFA92:  lda     #$20
        sta     $60
        lsr     a
        sta     $61
        lda     #$01
        sta     $64
        jsr     LFAB9
        lda     #$00
        sta     $65
        eor     #$80
        sta     $66
        lda     #$20
        sta     $61
        jsr     LFAC5
        jsr     LF95E
        lda     #$FF
        ldx     #$30
        nop
        nop
        rts

LFAB9:  jsr     LFA00
        cpx     #$21
        bne     LFAB9
        cmp     #$BF
        bne     LFAB9
        rts

LFAC5:  ldy     #$01
        sty     $64
        jsr     LF9E6
        bcs     LFAC5
LFACE:  jsr     LF925
        ldx     $12
        stx     $11
        sta     $12
        jsr     LF94B
        lda     $66
        and     #$7F
        sta     $65
        txa
        ora     #$80
        sta     $66
        lda     $11
        asl     a
        asl     a
        asl     a
        asl     a
        adc     $12
        beq     LFAC5
        nop
        nop
        nop
        nop
        ldy     #$41
        sty     $64
        jsr     LF900
        bcc     LFACE
        rts

        nop
        nop
        nop
LFB00:  jsr     LFA26
LFB03:  sta     $40,x
        inx
        cpx     #$28
        bne     LFB03
        jsr     LE035
        nop
        lda     #$14
        sta     $64
        cli
        cld
LFB14:  jsr     LFA00
        bne     LFB25
        jsr     LFA38
        lda     #$15
        sta     $06
        sta     $64
        jmp     LFB14

LFB25:  cpx     #$24
        bne     LFB3B
        cmp     #$7F
        bne     LFB3B
        nop
        nop
        jsr     LFB84
        jsr     LFA26
        jsr     LFFDE
        jmp     LFB00

LFB3B:  cpx     #$20
        bne     LFB5B
        cmp     #$7F
        bne     LFB46
        jmp     LE800

LFB46:  cmp     #$DF
        bne     LFB4D
        jmp     LF078

LFB4D:  cmp     #$BF
        bne     LFB54
        jsr     LF4E1
LFB54:  cmp     #$EF
        bne     LFB14
        jmp     LF3DD

LFB5B:  cpx     #$24
        bne     LFB90
        cmp     #$BF
        bne     LFB66
        jmp     LE416

LFB66:  cmp     #$DF
        bne     LFB14
        jmp     LE3FF

LFB6D:  sta     $66
        lda     #$01
        sta     $64
        jsr     LFA00
        cpx     #$21
        bne     LFB7B
        rts

LFB7B:  pla
        pla
LFB7D:  ldx     #$20
        lda     #$00
        jmp     LFB03

LFB84:  lda     #$00
        ldx     #$20
LFB88:  sta     $40,x
        inx
        cpx     #$28
        bne     LFB88
        rts

LFB90:  jmp     LE050

        nop
        nop
        nop
        nop
        nop
LFB98:  jsr     LFB84
        lda     #$7E
        jsr     LFB6D
        cmp     #$BF
        bne     LFB7D
        lda     #$30
        jsr     LFB6D
        cmp     #$DF
        bne     LFB7D
        lda     #$6D
        jsr     LFB6D
        cmp     #$EF
        bne     LFB7D
        sta     $0200
        jsr     LF725
        lda     #$77
        sta     $65
        lda     #$A5
        sta     $0200
        lda     #$4E
        sta     $66
LFBC9:  jsr     LFA00
        clc
        bcc     LFBC9
LFBCF:  lda     $0200
        cmp     #$A5
        bne     LFBD7
        rts

LFBD7:  jsr     LE710
        rts

        nop
LFBDC:  lda     #$00
        sta     $63
        lda     $61
        and     #$FE
        sta     $61
        lda     $1A
        sta     $30
        rts

LFBEB:  jsr     LFA4B
        jsr     LFA40
        rts

LFBF2:  ldx     #$F8
        jsr     LFA40
        rts

LFBF8:  ldx     #$FA
        jsr     LF7E6
        rts

        nop
        nop
        lda     #$00
        tax
LFC03:  sta     $00,x
        inx
        cpx     #$FF
        bne     LFC03
LFC0A:  lda     #$02
        sta     $01
        sta     $06
        sta     $800B
        sta     $808B
        jsr     LEBF2
        nop
        lda     #$FF
        sta     $8003
        sta     $8083
        lda     #$00
        sta     $8008
        sta     $8088
        lda     #$0D
        sta     $A403
        lda     #$70
        sta     $A402
        lda     #$0D
        sta     $A401
        lda     #$00
        sta     $A400
        lda     #$02
        sta     $8009
        lda     #$B8
        sta     $8089
        sta     $09
        lda     #$A0
        sta     $800E
        sta     $808E
        lda     #$03
        sta     $05
        ldx     #$FF
        txs
        stx     $20
        inx
        stx     $27
        stx     $0D
        stx     $11
        stx     $12
        stx     $26
        lda     #$04
        sta     $35
        jsr     LF4EF
        jmp     LE027

        pha
        txa
        pha
        tya
        pha
        ldx     $36
        lda     #$00
        nop
        nop
        nop
        nop
        nop
        nop
        inx
        cpx     #$10
        bne     LFC86
        ldx     #$00
LFC86:  stx     $36
        ldx     $37
        nop
        nop
        nop
        inx
        cpx     #$08
        bne     LFC94
        ldx     #$00
LFC94:  stx     $37
        ldx     $00
        inx
        cpx     #$28
        bne     LFC9F
        ldx     #$00
LFC9F:  stx     $00
        lda     $01
        beq     LFCE2
        ldx     #$00
        stx     $8038
        jmp     LFD2B

        nop
LFCAE:  bpl     LFCB4
        ldx     #$08
        bne     LFCBE
LFCB4:  cmp     #$20
        bpl     LFCBC
        ldx     #$04
        bne     LFCBE
LFCBC:  ldx     #$00
LFCBE:  lda     $8000,x
        tay
        ldx     $00
        cpy     #$FF
        beq     LFCE5
        lda     $01
        cmp     #$02
        beq     LFCD8
        cpx     $02
        bne     LFCE9
        cpy     $03
        bne     LFCE9
        beq     LFCE0
LFCD8:  cpx     $02
        beq     LFCE2
        stx     $02
        sty     $03
LFCE0:  dec     $01
LFCE2:  clc
        bcc     LFCF3
LFCE5:  cpx     $02
        bne     LFCE2
LFCE9:  lda     #$02
        sta     $01
        lda     #$FF
        sta     $02
        bne     LFCE2
LFCF3:  ldx     $36
        lda     $40,x
        sta     $8010,x
        lda     $50,x
        sta     $8020,x
        ldx     $37
        lda     $60,x
        sta     $8030,x
        ldx     $00
        cpx     $04
        bne     LFD15
        lda     $06
        beq     LFD15
        lda     #$FF
        sta     $8010,x
LFD15:  ldy     $0C
        cpy     #$20
        bpl     LFD24
        lda     $06
        beq     LFD24
        jsr     LF6ED
        nop
        nop
LFD24:  pla
        tay
        pla
        tax
        pla
        cli
        rti

LFD2B:  ldx     $00
        lda     #$00
        sta     $8010,x
        lda     $00
        cmp     #$10
        jmp     LFCAE

        nop
        beq     LFD61
        lda     $01
        cmp     #$02
        beq     LFD4C
        cpx     $02
        bne     LFD65
        cpy     $03
        bne     LFD65
        beq     LFD54
LFD4C:  cpx     $02
        beq     LFD56
        stx     $02
        sty     $03
LFD54:  dec     $01
LFD56:  pla
        sta     $800F
        pla
        tay
        pla
        tax
        pla
        cli
        rti

LFD61:  cpx     $02
        bne     LFD56
LFD65:  lda     #$02
        sta     $01
        lda     #$FF
        sta     $02
        bne     LFD56
        nop
        pha
        txa
        pha
        tya
        pha
        lda     $07
        beq     LFD80
        lda     $0A
        ldx     $0B
        jmp     LFD84

LFD80:  lda     L0008
        ldx     $09
LFD84:  sta     $8088
        jmp     LE010

LFD8A:  jmp     LE270

        nop
LFD8E:  dec     $05
        lda     $05
        beq     LFDAB
        cmp     #$01
        beq     LFD9D
        nop
        nop
        nop
        bne     LFDDD
LFD9D:  nop
        nop
        nop
        jsr     LFDE5
        nop
        nop
        nop
        sta     $09
        jmp     LFDDD

LFDAB:  inc     $04
        ldx     $04
        cpx     $0C
        bne     LFDBA
        ldx     #$00
        stx     $04
        nop
        beq     LFE1A
LFDBA:  jmp     LF16B

LFDBD:  jmp     LF056

LFDC0:  ldy     #$00
LFDC2:  asl     a
        bcs     LFE1F
        ldx     #$00
LFDC7:  sta     $8090,y
        jsr     LE76B
        iny
        cpy     #$08
        bne     LFDC2
        lda     $35
        sta     $05
        sta     $8098
        pla
        jmp     LE55B

LFDDD:  jmp     LE553

LFDE0:  tax
        pla
        cli
        rti

        nop
LFDE5:  lda     #$00
        sta     $808F
        sta     $10
        ldx     #$80
LFDEE:  txa
        ora     $10
        tay
        sta     $808F
        jmp     LFE07

LFDF8:  bpl     LFDFF
        tya
        ora     $10
        sta     $10
LFDFF:  txa
        lsr     a
        tax
        bne     LFDEE
        jmp     LFE14

LFE07:  txa
        ldx     #$04
LFE0A:  dex
        bne     LFE0A
        tax
        lda     $8080
        jmp     LFDF8

LFE14:  jmp     LFA4F

        .byte   $A3
        .byte   $0D
        nop
LFE1A:  lda     $0D
        jmp     LFE34

LFE1F:  nop
        nop
        jmp     LF500

        nop
        ldx     #$30
LFE27:  dex
        bne     LFE27
        sta     $8099
LFE2D:  pla
        tay
        pla
        tax
        jmp     LFDE0

LFE34:  bne     LFE44
        nop
        nop
        jmp     LE604

        nop
LFE3C:  nop
        nop
        nop
LFE3F:  ldx     #$00
        jmp     LFDBA

LFE44:  lda     $28
        beq     LFE51
        lda     #$20
LFE4A:  sta     $27
        jsr     LE521
        beq     LFE3F
LFE51:  inc     $0D
LFE53:  ldy     $0D
        lda     ($2C),y
        beq     LFE61
        cmp     #$FF
        bne     LFEB4
        lda     #$10
        bne     LFE4A
LFE61:  lda     $0E
        bne     LFE7C
        lda     $26
        beq     LFE6D
        lda     #$02
        bne     LFE4A
LFE6D:  lda     $29
        beq     LFE76
        jsr     LFED5
        bne     LFE4A
LFE76:  lda     #$02
        sta     $0D
        bne     LFE53
LFE7C:  inc     $0E
LFE7E:  ldy     $0E
        lda     ($2A),y
        beq     LFE8F
        jsr     LFED5
        bne     LFE4A
        lda     #$02
        nop
        nop
        bne     LFE76
LFE8F:  lda     $0F
        bne     LFEA1
        lda     $26
        beq     LFE9B
        lda     #$04
        bne     LFE4A
LFE9B:  lda     #$02
        sta     $0E
        bne     LFE7E
LFEA1:  inc     $0F
        ldy     $0F
        lda     ($30),y
        bne     LFEAD
        lda     #$08
        bne     LFE4A
LFEAD:  jsr     LFEF4
        bne     LFE4A
        beq     LFE9B
LFEB4:  jsr     LFF13
        bne     LFE4A
        jmp     LF13B

LFEBC:  tax
        and     #$0F
        sta     $12
        txa
        lsr     a
        lsr     a
        lsr     a
        lsr     a
        sta     $11
        rts

LFEC9:  jsr     LFEBC
        jsr     LF9A3
        lda     $0200
        cmp     #$A5
        rts

LFED5:  jsr     LFEC9
        bne     LFEF1
        lda     $02C8,x
        sta     $2C
        lda     $02C9,x
        sta     $2D
        beq     LFEEE
        ldy     #$00
        lda     ($2C),y
        sta     $24
        tya
        rts

LFEEE:  lda     #$82
        rts

LFEF1:  lda     #$90
        rts

LFEF4:  jsr     LFEC9
        bne     LFF10
        lda     $038E,x
        sta     $2A
        lda     $038F,x
        sta     $2B
        beq     LFF0D
        ldy     #$00
        lda     ($2A),y
        sta     $23
        tya
        rts

LFF0D:  lda     #$84
        rts

LFF10:  lda     #$90
        rts

LFF13:  jsr     LFEC9
        beq     LFF1B
        lda     #$90
        rts

LFF1B:  lda     $0202,x
        sta     $2E
        lda     $0203,x
        sta     $2F
        bne     LFF2A
        lda     #$81
        rts

LFF2A:  jsr     LF197
        nop
        tax
        and     #$80
        sta     $14
        txa
        and     #$40
        sta     $13
        txa
        and     #$1F
        sta     $0C
        inc     $0C
        txa
        and     #$20
        bne     LFF51
LFF44:  iny
        lda     ($2E),y
        sta     $3F,y
        cpy     $0C
        bne     LFF44
        iny
        bne     LFF6B
LFF51:  tya
        tax
        jsr     LFA2E
LFF56:  iny
        lda     ($2E),y
        tax
        and     #$C0
        .byte   $C9
LFF5D:  cpy     #$D0
        .byte   $0B
        txa
        and     #$3F
        tax
        iny
        lda     ($2E),y
        sta     $40,x
        bne     LFF56
LFF6B:  ldx     #$00
LFF6D:  lda     ($2E),y
        beq     LFF7D
        sta     $68,x
        inx
        iny
        lda     ($2E),y
        sta     $68,x
        inx
        iny
        bne     LFF6D
LFF7D:  sta     $68,x
LFF7F:  lda     $0D
        bne     LFF8C
        lda     $10
        sta     $0B
        sta     $07
        lda     #$00
        rts

LFF8C:  lda     $0E
        bne     LFFAB
        lda     $20
        bne     LFFA0
LFF94:  ldy     #$80
LFF96:  jsr     LF78B
LFF99:  sta     $0B
        sta     $07
        lda     #$00
        rts

LFFA0:  lda     $10
        tax
        sec
        sbc     #$80
        sta     $24
        txa
        bne     LFF99
LFFAB:  lda     $21
        bne     LFFB1
        beq     LFF94
LFFB1:  lda     $10
        clc
        bcc     LFF99
        sta     ($30),y
        lda     ($30),y
        tax
        ldy     #$80
        jsr     LF78D
        tax
        ldy     $23
        jsr     LF78D
        tay
        jmp     LFF96

        bpl     LFF5D
        bmi     LFF7F
        bmi     L0008
        sbc     $23
LFFD2:  tay
        clc
        bcc     LFF96
        nop
        nop
        nop
        nop
        nop
        nop
        beq     LFFD2
LFFDE:  lda     #$01
        ldx     #$7E
LFFE2:  sta     $0201
        stx     $66
        jsr     LFA00
        cmp     #$FD
        beq     LFFF3
        cmp     #$BF
        jmp     LF5F2

LFFF3:  lda     #$00
        ldx     #$30
        bne     LFFE2
LFFF9:  nop
        bvs     LFFF9
LFFFC:  brk
        .byte   $FC
        bvs     LFFFC
