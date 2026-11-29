.macro ADD16_8 addr, value
        LDA addr
        CLC
        ADC value
        STA addr
        BCC :+
        INC addr + 1
:
.endmacro

.macro STXY addr
        STX  addr
        STY  addr+1
.endmacro

.macro LDXY addr
        LDX  addr
        LDY  addr+1
.endmacro

.macro LDXYI value
        LDX  #<value
        LDY  #>value
.endmacro

.macro INC16 addr
        INC addr
        BNE :+
        INC addr + 1
:
.endmacro

.macro DEC16 addr
        DEC addr
        BPL :+
        DEC addr + 1
:
.endmacro

.macro CMP16 addr1, addr2
        LDA addr1
        CMP addr2
        BNE :+
        LDA addr1 + 1
        CMP addr2 + 1
:
.endmacro

.macro CPY16 addr1, addr2
        LDA     addr1
        STA     addr2
        LDA     addr1 + $01
        STA     addr2 + $01
.endmacro

.macro PUSH_AXY
        PHA                     ; A -> stack
        TXA
        PHA                     ; X -> stack
        TYA
        PHA                     ; Y -> stack
.endmacro

.macro POP_AXY
        PLA
        TAY                     ; Y <- stack
        PLA
        TAX                     ; X <- stack
        PLA
.endmacro

.macro PUSH_AX
        PHA                     ; A -> stack
        TXA
        PHA                     ; X -> stack
.endmacro

.macro POP_AX
        PLA
        TAX                     ; X <- stack
        PLA
.endmacro
